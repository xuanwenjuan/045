import torch
import torch.nn as nn
from torchvision import models
from typing import Dict


def create_resnet18(num_classes: int = 2, pretrained: bool = False) -> nn.Module:
    model = models.resnet18(pretrained=pretrained)
    num_ftrs = model.fc.in_features
    model.fc = nn.Linear(num_ftrs, num_classes)
    return model


def get_parameters(model: nn.Module) -> Dict[str, torch.Tensor]:
    return {k: v.clone() for k, v in model.state_dict().items()}


def set_parameters(model: nn.Module, params: Dict[str, torch.Tensor]):
    model.load_state_dict(params)


def compute_gradients(
    old_params: Dict[str, torch.Tensor],
    new_params: Dict[str, torch.Tensor]
) -> Dict[str, torch.Tensor]:
    gradients = {}
    for key in old_params.keys():
        gradients[key] = new_params[key] - old_params[key]
    return gradients


def apply_gradients(model: nn.Module, gradients: Dict[str, torch.Tensor], lr: float = 1.0):
    state_dict = model.state_dict()
    for key, grad in gradients.items():
        if key in state_dict:
            state_dict[key] = state_dict[key] + lr * grad
    model.load_state_dict(state_dict)
