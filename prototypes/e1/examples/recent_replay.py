"""Example client replacement. Train on the most recent full windows in order."""

from collections import deque

import numpy as np


def validate_config(config):
    if config["replay_options"]:
        return ["Recent replay accepts no additional options"]
    return []


class RecentReplay:
    def __init__(self, config):
        settings = config["training"]
        self.batch_size = settings["batch_size"]
        self.sequence = deque(maxlen=settings["sequence_length"])
        self.windows = deque(maxlen=self.batch_size)

    def append(self, transition):
        self.sequence.append(transition)
        if len(self.sequence) == self.sequence.maxlen:
            self.windows.append(tuple(self.sequence))
        if transition["done"]:
            self.sequence.clear()

    def sample(self):
        if len(self.windows) < self.batch_size:
            return None
        return {
            "states": np.array([[t["state"] for t in w] for w in self.windows], dtype=np.float32),
            "next_states": np.array([[t["next_state"] for t in w] for w in self.windows], dtype=np.float32),
            "actions": np.array([w[-1]["action"] for w in self.windows], dtype=np.int64),
            "rewards": np.array([w[-1]["reward"] for w in self.windows], dtype=np.float32),
            "dones": np.array([w[-1]["done"] for w in self.windows], dtype=np.bool_),
        }


def build_replay(config):
    return RecentReplay(config)
