"""Compose model inference, ordinary epsilon, and safe exploration."""

from collections.abc import Iterable

import torch

from snakelab.game.GameState import GameState
from snakelab.nn.EpsilonAlgo import EpsilonAlgo
from snakelab.nn.EpsilonNiceAlgo import EpsilonNiceAlgo
from snakelab.nn.SequenceModel import SequenceModel


class ActionPolicy:
    """Choose an action from the complete rolling observation window."""

    def __init__(
        self, *, model: SequenceModel, epsilon: EpsilonAlgo,
        epsilon_nice: EpsilonNiceAlgo, device: torch.device,
    ) -> None:
        self.model = model
        self.epsilon = epsilon
        self.epsilon_nice = epsilon_nice
        self.device = device

    def select_action(self, history: Iterable[tuple[float, ...]], state: GameState) -> int:
        return self.decision(history, state)[0]

    def decision(self, history: Iterable[tuple[float, ...]], state: GameState
                 ) -> tuple[int, int | None, torch.Tensor | None]:
        """Return executed action, suggestion and output from the same decision."""
        random_action = self.epsilon.maybe_random_action()
        if random_action is not None:
            return random_action, None, None

        states = torch.as_tensor(tuple(history), dtype=torch.float32, device=self.device)
        self.model.eval()
        with torch.inference_mode():
            output = self.model(states)
            suggested = int(output.argmax(dim=1).item())
        action = self.epsilon_nice.select_action(suggested, state, self.epsilon.current)
        return action, suggested, output
