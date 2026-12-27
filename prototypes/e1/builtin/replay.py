"""Adapt the sequence replay store to the E1 mapping contract without copying arrays."""

import logging

from snakelab.constants.DGame import DGameDef
from snakelab.nn.ReplayMemory import ReplayMemory, Transition
from snakelab.server.Simulator import _derived_seed


def validate_config(config):
    if config["replay_options"]:
        return ["The built-in replay accepts no additional options"]
    return []


class Replay:
    def __init__(self, config):
        settings = config["training"]
        self.memory = ReplayMemory(
            state_size=DGameDef.OBSERVATION_SIZE, sequence_length=settings["sequence_length"],
            batch_size=settings["batch_size"], max_frames=settings["replay_max_frames"],
            seed=_derived_seed(config["seed"], "replay"), log=logging.getLogger(__name__),
        )

    def append(self, transition):
        self.memory.append(Transition(**transition))

    def sample(self):
        batch = self.memory.sample()
        if batch is None:
            return None
        return dict(states=batch.states, actions=batch.actions, rewards=batch.rewards,
                    next_states=batch.next_states, dones=batch.dones)


def build_replay(config):
    return Replay(config)
