"""E1 adapter for the existing CPU models."""

import logging

from snakelab.nn.RNNModel import RNNModel
from snakelab.nn.TransformerModel import TransformerModel
from snakelab.server.Simulator import _derived_seed


def validate_config(config):
    if config["model_options"]:
        return ["The built-in model accepts no additional options"]
    return []


def build_model(config):
    settings = config["model"]
    kwargs = dict(seed=_derived_seed(config["seed"], "model"), log=logging.getLogger(__name__),
                  hidden_size=settings["hidden_size"], dropout=settings["dropout"],
                  layers=settings["layers"])
    if settings["type"] == "transformer":
        return TransformerModel(**kwargs, heads=settings["heads"],
                                max_sequence_length=config["training"]["sequence_length"])
    return RNNModel(**kwargs)
