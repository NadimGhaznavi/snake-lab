"""Use Snake Lab's Double DQN training with either registered replay implementation."""

import logging
import torch

from snakelab.nn.ReplayMemory import ReplayBatch
from snakelab.nn.Trainer import Trainer


def validate_config(config):
    if config["training_options"]:
        return ["The built-in trainer accepts no additional options"]
    return []


def build_trainer(config, model, replay):
    class Batches:
        def sample(self):
            sample = replay.sample()
            return None if sample is None else ReplayBatch(**sample)

    settings = config["training"]
    return Trainer(
        model=model, replay=Batches(), device=torch.device("cpu"),
        learning_rate=settings["learning_rate"], gamma=settings["gamma"], tau=settings["tau"],
        max_gradient_norm=settings["max_gradient_norm"], log=logging.getLogger(__name__),
    )
