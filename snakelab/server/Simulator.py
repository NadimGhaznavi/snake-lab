"""Snake Lab simulation runtime."""

from __future__ import annotations

import asyncio
import hashlib
import random
from collections import deque
from copy import deepcopy
from dataclasses import dataclass, field
from typing import Any, Callable

import torch

from snakelab.constants.DGame import DGameDef
from snakelab.constants.DModule import DModule
from snakelab.constants.DMyLog import DMyLogDef
from snakelab.constants.DSnakeLab import DSnakeLab
from snakelab.nn.EpsilonAlgo import EpsilonAlgo
from snakelab.nn.EpsilonNiceAlgo import EpsilonNiceAlgo
from snakelab.nn.ActionPolicy import ActionPolicy
from snakelab.game.GameState import GameState
from snakelab.constants.DGame import Outcome
from snakelab.game.RewardConfig import RewardConfig
from snakelab.game.SnakeGame import SnakeGame
from snakelab.nn.ReplayMemory import ReplayMemory, Transition
from snakelab.nn.RNNModel import RNNModel
from snakelab.nn.SequenceModel import SequenceModel
from snakelab.nn.TransformerModel import TransformerModel
from snakelab.server.SimulationControl import SimulationControl
from snakelab.game.BoardSnapshot import BoardSnapshot
from snakelab.zmq.FrameTelemetry import FrameTelemetry
from snakelab.nn.Trainer import Trainer
from snakelab.utils.MyLog import MyLog


@dataclass(frozen=True, slots=True)
class EpisodeResult:
    """Completed state for one independently reproducible episode."""

    episode: int
    seed: int
    score: int
    reward: float
    steps: int
    outcome: Outcome
    epsilon: float
    epsilon_injections: int
    loss: float | None
    epsilon_nice_injections: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "episode": self.episode,
            "seed": self.seed,
            "score": self.score,
            "reward": self.reward,
            "steps": self.steps,
            "outcome": self.outcome.value,
            "epsilon": self.epsilon,
            "epsilon_injections": self.epsilon_injections,
            "loss": self.loss,
            "epsilon_nice_injections": self.epsilon_nice_injections,
        }


@dataclass(frozen=True, slots=True)
class HighScoreSnapshot:
    """A board at one move, also used for the episode's high-score snapshot."""

    episode: int
    board: GameState

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": 1,
            "episode": self.episode,
            "step": self.board.move_count,
            "board": BoardSnapshot.from_game_state(self.board).to_dict(),
        }


@dataclass(slots=True)
class SimulationState:
    """Mutable run-level progress and completed episode results."""

    total_epochs: int
    completed_epochs: int = 0
    total_steps: int = 0
    high_score: int = 0
    total_reward: float = 0.0
    total_epsilon_injections: int = 0
    total_epsilon_nice_injections: int = 0
    last_loss: float | None = None
    episodes: list[EpisodeResult] = field(default_factory=list)
    high_score_snapshot: HighScoreSnapshot | None = None
    high_score_frames: list[HighScoreSnapshot] = field(default_factory=list)

    def record(self, result: EpisodeResult) -> None:
        self.episodes.append(result)
        self.completed_epochs += 1
        self.total_steps += result.steps
        self.high_score = max(self.high_score, result.score)
        self.total_reward += result.reward
        self.total_epsilon_injections += result.epsilon_injections
        self.total_epsilon_nice_injections += result.epsilon_nice_injections
        self.last_loss = result.loss

    def summary(self) -> dict[str, Any]:
        return {
            "epochs": self.total_epochs,
            "completed_epochs": self.completed_epochs,
            "total_steps": self.total_steps,
            "high_score": self.high_score,
            "total_reward": self.total_reward,
            "epsilon_injections": self.total_epsilon_injections,
            "epsilon_nice_injections": self.total_epsilon_nice_injections,
            "last_loss": self.last_loss,
        }


EpisodeCallback = Callable[[EpisodeResult, SimulationState], None]
FrameCallback = Callable[[FrameTelemetry], None]


def _derived_seed(master_seed: int, namespace: str, index: int = 0) -> int:
    """Derive a stable independent seed without sharing RNG consumption."""
    material = f"snake-lab-v1:{master_seed}:{namespace}:{index}".encode()
    digest = hashlib.blake2b(material, digest_size=8).digest()
    return int.from_bytes(digest, "big") & ((1 << 63) - 1)


class Simulator:
    """Execute one isolated, serial simulation from a resolved configuration."""

    def __init__(
        self,
        config: dict[str, Any],
        log_file: str | None = DSnakeLab.SERVER_LOG_FILE,
        torch_module: Any = torch,
        log: MyLog | None = None,
        on_episode: EpisodeCallback | None = None,
        on_frame: FrameCallback | None = None,
        runtime_control: SimulationControl | None = None,
        frame_enabled: Callable[[], bool] | None = None,
    ) -> None:
        self.config = deepcopy(config)
        self._torch = torch_module
        self._torch.set_num_threads(DSnakeLab.PYTORCH_NUM_THREADS)
        self._log_file = log_file
        self._provided_log = log
        self._on_episode = on_episode
        self._on_frame = on_frame
        self.trace_episode = None
        self._frame_enabled = frame_enabled
        self._frame_telemetry_active: bool | None = None
        self.runtime_control = runtime_control or SimulationControl()
        self.log = log or MyLog(
            client_id=DModule.SIMULATOR,
            log_level=DMyLogDef.DEFAULT_LOG_LEVEL,
            log_file=log_file,
            to_console=True,
        )
        # Serial game steps and small policy calls run entirely on the CPU.
        self.device = self._torch.device("cpu")
        self._location = "CPU"

        self.state = SimulationState(total_epochs=self.config["epochs"])
        self.model: SequenceModel | None = None
        self.replay: ReplayMemory | None = None
        self.trainer: Trainer | None = None
        self.epsilon: EpsilonAlgo | None = None
        self.epsilon_nice: EpsilonNiceAlgo | None = None
        self.policy: ActionPolicy | None = None
        self._started = False

    @property
    def runtime_description(self) -> str:
        return (
            f"Simulation running on {self._location}: "
            f"torch_threads={self._torch.get_num_threads()}, "
            f"torch_interop_threads={self._torch.get_num_interop_threads()}"
        )

    def probe_runtime(self) -> None:
        """Exercise the selected device and report where work is running."""
        probe = self._torch.ones(1, device=self.device)
        (probe + 1).sum().item()
        self.log.info(self.runtime_description)

    def _component_log_args(self) -> dict[str, Any]:
        if self._provided_log is not None:
            return {"log": self._provided_log}
        return {"log_file": self._log_file}

    def _setup(self) -> None:
        """Construct all configured runtime components for one run."""
        master_seed = self.config["seed"]
        model_config = self.config["model"]
        training = self.config["training"]
        epsilon = self.config["epsilon"]
        log_args = self._component_log_args()

        model_args = dict(
            seed=_derived_seed(master_seed, "model"),
            hidden_size=model_config["hidden_size"], dropout=model_config["dropout"],
            layers=model_config["layers"], **log_args,
        )
        if model_config["type"] == "transformer":
            self.model = TransformerModel(
                **model_args, heads=model_config["heads"],
                max_sequence_length=training["sequence_length"],
            )
        else:
            self.model = RNNModel(**model_args)
        self.replay = ReplayMemory(
            state_size=DGameDef.OBSERVATION_SIZE,
            sequence_length=training["sequence_length"],
            batch_size=training["batch_size"],
            max_frames=training["replay_max_frames"],
            seed=_derived_seed(master_seed, "replay"),
            **log_args,
        )
        self.trainer = Trainer(
            model=self.model,
            replay=self.replay,
            device=self.device,
            learning_rate=training["learning_rate"],
            gamma=training["gamma"],
            tau=training["tau"],
            max_gradient_norm=training["max_gradient_norm"],
            **log_args,
        )
        self.epsilon = EpsilonAlgo(
            rng=random.Random(_derived_seed(master_seed, "epsilon")),
            initial=epsilon["initial"],
            minimum=epsilon["minimum"],
            decay=epsilon["decay"],
            **log_args,
        )
        self.epsilon_nice = EpsilonNiceAlgo(
            rng=random.Random(_derived_seed(master_seed, "epsilon_nice")),
            **self.config["epsilon_nice"], **log_args,
        )
        self.policy = ActionPolicy(
            model=self.model, epsilon=self.epsilon, epsilon_nice=self.epsilon_nice,
            device=self.device,
        )

    def _new_game(self, episode: int) -> SnakeGame:
        game = self.config["game"]
        reward_values = game["rewards"]
        return SnakeGame(
            seed=_derived_seed(self.config["seed"], "episode", episode),
            episode_id=episode,
            grid_size=(game["board_width"], game["board_height"]),
            initial_snake_length=game["initial_snake_length"],
            max_moves_multiplier=game["max_moves_multiplier"],
            rewards=RewardConfig(**reward_values),
        )

    async def _run_episode(self, episode: int) -> EpisodeResult:
        game = self._new_game(episode)
        current_board = game.state
        frames = [HighScoreSnapshot(episode, current_board)]
        observation = game.observe()
        history: deque[tuple[float, ...]] = deque(
            [observation] * self.config["training"]["sequence_length"],
            maxlen=self.config["training"]["sequence_length"],
        )
        episode_reward = 0.0
        episode_epsilon = self.epsilon.current
        self.epsilon_nice.reset_episode()

        trace = self.trace_episode(episode) if self.trace_episode else None
        while True:
            if trace is None:
                action = self.policy.select_action(history, game.state)
                step = game.step(action)
            else:
                before = game.state
                action, suggested, output = self.policy.decision(history, before)
                step = game.step(action)
                trace(before, observation, suggested, output, action, step)
            frames.append(HighScoreSnapshot(episode, step.new_state))
            if step.new_state.score > current_board.score:
                current_board = step.new_state
            self.replay.append(
                Transition(
                    state=observation,
                    action=action,
                    reward=step.reward,
                    next_state=step.observation,
                    done=step.done,
                )
            )
            episode_reward += step.reward
            # Check demand before constructing the frame and board snapshot.
            frame_active = self._on_frame is not None and (
                self._frame_enabled is None or self._frame_enabled()
            )
            if frame_active != self._frame_telemetry_active:
                self._frame_telemetry_active = frame_active
                status = "enabled" if frame_active else "disabled"
                self.log.info(f"Per-move telemetry {status}")
            if frame_active:
                self._on_frame(
                    FrameTelemetry.from_step(
                        episode=episode,
                        action=action,
                        result=step,
                    )
                )

            if step.done:
                await asyncio.sleep(0)
                break
            observation = step.observation
            history.append(observation)
            await self.runtime_control.checkpoint()

        loss = self.trainer.train()
        result = EpisodeResult(
            episode=episode,
            seed=game.seed,
            score=game.state.score,
            reward=episode_reward,
            steps=game.state.move_count,
            outcome=step.outcome,
            epsilon=episode_epsilon,
            epsilon_injections=self.epsilon.episode_injections,
            loss=loss,
            epsilon_nice_injections=self.epsilon_nice.episode_injections,
        )
        self.epsilon.episode_completed()
        if (
            self.state.high_score_snapshot is None
            or result.score >= self.state.high_score
        ):
            self.state.high_score_snapshot = HighScoreSnapshot(episode, current_board)
            self.state.high_score_frames = frames
        return result

    async def run(self) -> SimulationState:
        """Run every configured episode and return the run-level state."""
        if self._started:
            raise RuntimeError("a Simulator instance can only run once")
        self._started = True
        self.probe_runtime()
        await asyncio.sleep(0)
        self._setup()
        await asyncio.sleep(0)

        for episode in range(1, self.config["epochs"] + 1):
            await self.runtime_control.checkpoint(apply_delay=False)
            result = await self._run_episode(episode)
            self.state.record(result)
            if self._on_episode is not None:
                self._on_episode(result, self.state)
            if episode % 100 == 0 or episode == self.config["epochs"]:
                self.log.info(
                    f"Completed epoch {episode}/{self.config['epochs']}: "
                    f"score={result.score}, high_score={self.state.high_score}"
                )
                self.log.info(f"EpsilonNice statistics: {self.epsilon_nice.get_stats()}")
            if episode < self.config["epochs"]:
                await self.runtime_control.checkpoint()

        return self.state
