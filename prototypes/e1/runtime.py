"""Worker-only bridges between registered factories and the existing CPU game."""

import asyncio
from collections import Counter
from collections.abc import Mapping
import logging
import math
import random
from types import MappingProxyType

import numpy as np
import torch

from prototypes.e1.entity import Role, VERSIONS
from snakelab.constants.DGame import DGameDef
from snakelab.nn.ActionPolicy import ActionPolicy
from snakelab.nn.EpsilonAlgo import EpsilonAlgo
from snakelab.nn.EpsilonNiceAlgo import EpsilonNiceAlgo
from snakelab.server.Simulator import Simulator, _derived_seed


def freeze(value):
    if isinstance(value, dict):
        return MappingProxyType({k: freeze(v) for k, v in value.items()})
    if isinstance(value, list):
        return tuple(freeze(v) for v in value)
    return value


class ImplementationError(Exception):
    def __init__(self, role, operation, reason):
        self.role = role
        self.operation = operation
        super().__init__(str(reason))


def invoke(role, operation, function, *args):
    try:
        return function(*args)
    except ImplementationError:
        raise
    except Exception as exc:
        raise ImplementationError(role, operation, f"{type(exc).__name__}: {exc}") from exc


class Model(torch.nn.Module):
    def __init__(self, model):
        super().__init__()
        if not isinstance(model, torch.nn.Module):
            raise TypeError("Expected a torch.nn.Module")
        self.model = model

    def forward(self, states):
        if states.ndim == 2:
            states = states.unsqueeze(0)
        values = invoke(Role.MODEL, "forward", self.model, states)
        expected = (states.shape[0], DGameDef.ACTION_COUNT)
        if (not isinstance(values, torch.Tensor) or values.dtype != torch.float32
                or values.device.type != "cpu" or tuple(values.shape) != expected):
            actual = (f"{values.device} {values.dtype} {tuple(values.shape)}"
                      if isinstance(values, torch.Tensor) else type(values).__name__)
            raise ImplementationError(Role.MODEL, "forward", f"Expected CPU float32 {expected}, got {actual}")
        return values


class Replay:
    def __init__(self, replay, settings, calls):
        self.replay = replay
        self.calls = calls
        if not all(callable(getattr(replay, key, None)) for key in ("append", "sample")):
            raise TypeError("Expected append and sample")
        batch = settings["batch_size"]
        shape = (batch, settings["sequence_length"], DGameDef.OBSERVATION_SIZE)
        self.fields = {"states": (np.float32, shape), "next_states": (np.float32, shape),
                       "actions": (np.int64, (batch,)), "rewards": (np.float32, (batch,)),
                       "dones": (np.bool_, (batch,))}

    def append(self, transition):
        self.calls["append"] += 1
        row = dict(state=transition.state, next_state=transition.next_state, action=transition.action,
                   reward=float(transition.reward), done=transition.done)
        if invoke(Role.REPLAY, "append", self.replay.append, row) is not None:
            raise ImplementationError(Role.REPLAY, "append", "Expected None")

    def sample(self):
        self.calls["sample"] += 1
        result = invoke(Role.REPLAY, "sample", self.replay.sample)
        if result is None:
            return None
        if not isinstance(result, Mapping):
            raise ImplementationError(Role.REPLAY, "sample", "Expected a batch mapping or None")
        for name, (dtype, shape) in self.fields.items():
            field = result.get(name)
            if not isinstance(field, np.ndarray) or field.dtype != dtype or field.shape != shape:
                actual = (f"{field.dtype} {field.shape}"
                          if isinstance(field, np.ndarray) else type(field).__name__)
                raise ImplementationError(Role.REPLAY, "sample",
                                          f"Expected {name} {np.dtype(dtype)} {shape}, got {actual}")
        if np.any(result["actions"] < 0) or np.any(result["actions"] >= DGameDef.ACTION_COUNT):
            raise ImplementationError(Role.REPLAY, "sample", "Expected actions in the range 0–2")
        self.calls["batches"] += 1
        return {key: result[key] for key in self.fields}


class Training:
    def __init__(self, trainer):
        if not callable(getattr(trainer, "train", None)):
            raise TypeError("Expected train")
        self.trainer = trainer

    def train(self):
        value = invoke(Role.TRAINING, "train", self.trainer.train)
        if value is not None and (type(value) is not float or not math.isfinite(value)):
            raise ImplementationError(Role.TRAINING, "train", "Expected finite float or None")
        return value


class SelectedSimulator(Simulator):
    def __init__(self, config, modules, emit=None):
        self.modules = modules
        self.calls = Counter()
        self.rows = []
        self.completed = 0

        def record(result, state):
            self.completed = state.completed_epochs
            (emit or self.rows.append)(result.to_dict())

        super().__init__(config, log=logging.getLogger(__name__), on_episode=record)

    def _setup(self):
        config = freeze(self.config)
        model = invoke(Role.MODEL, "build_model", self.modules[Role.MODEL].build_model, config)
        self.model = invoke(Role.MODEL, "build_model", Model, model)
        replay = invoke(Role.REPLAY, "build_replay", self.modules[Role.REPLAY].build_replay, config)
        self.replay = invoke(Role.REPLAY, "build_replay", Replay, replay, config["training"], self.calls)
        trainer = invoke(Role.TRAINING, "build_trainer", self.modules[Role.TRAINING].build_trainer,
                         config, self.model, self.replay)
        self.trainer = invoke(Role.TRAINING, "build_trainer", Training, trainer)
        seed = config["seed"]
        self.epsilon = EpsilonAlgo(rng=random.Random(_derived_seed(seed, "epsilon")),
                                   log=self.log, **config["epsilon"])
        self.epsilon_nice = EpsilonNiceAlgo(rng=random.Random(_derived_seed(seed, "epsilon_nice")),
                                            log=self.log, **config["epsilon_nice"])
        self.policy = ActionPolicy(model=self.model, epsilon=self.epsilon,
                                   epsilon_nice=self.epsilon_nice, device=self.device)


def execute(config, sources, load, emit=None):
    modules = {}
    errors = []
    settings = freeze(config)
    simulation = None
    try:
        for role in Role:
            module = invoke(role, "import", load, role, sources[role])
            modules[role] = module
            messages = invoke(role, "validate_config", module.validate_config, settings)
            if not isinstance(messages, list) or any(not isinstance(m, str) for m in messages):
                raise ImplementationError(role, "validate_config", "Expected list[str]")
            errors.extend({"role": role, "version": config[VERSIONS[role]], "error": message}
                          for message in messages)
        if errors:
            return {"status": "rejected", "errors": errors}
        simulation = SelectedSimulator(config, modules, emit)
        torch.set_num_threads(1)
        state = asyncio.run(simulation.run())
    except ImplementationError as exc:
        return {"status": "failed", "role": exc.role, "version": config[VERSIONS[exc.role]],
                "operation": exc.operation, "error": str(exc),
                "epoch": (simulation.completed + 1 if simulation and exc.operation in
                          ("append", "sample", "train", "forward") else None)}
    return {"status": "completed", "epochs": simulation.rows, "summary": state.summary(),
            "replay_calls": dict(simulation.calls), "torch_threads": torch.get_num_threads(),
            "interop_threads": torch.get_num_interop_threads()}
