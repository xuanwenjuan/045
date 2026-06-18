import numpy as np
import torch
import torch.nn as nn
from typing import Dict, List, Tuple, Optional
import logging

logger = logging.getLogger(__name__)


class BottomNetworkCT(nn.Module):
    def __init__(self, hidden_dim: int = 256):
        super().__init__()
        self.conv_layers = nn.Sequential(
            nn.Conv2d(1, 32, kernel_size=3, padding=1),
            nn.BatchNorm2d(32),
            nn.ReLU(),
            nn.MaxPool2d(2),
            nn.Conv2d(32, 64, kernel_size=3, padding=1),
            nn.BatchNorm2d(64),
            nn.ReLU(),
            nn.MaxPool2d(2),
            nn.Conv2d(64, 128, kernel_size=3, padding=1),
            nn.BatchNorm2d(128),
            nn.ReLU(),
            nn.AdaptiveAvgPool2d((1, 1)),
        )
        self.fc = nn.Linear(128, hidden_dim)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.conv_layers(x)
        x = x.view(x.size(0), -1)
        return self.fc(x)


class BottomNetworkSerum(nn.Module):
    def __init__(self, input_dim: int = 20, hidden_dim: int = 128):
        super().__init__()
        self.network = nn.Sequential(
            nn.Linear(input_dim, 64),
            nn.BatchNorm1d(64),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(64, hidden_dim),
            nn.BatchNorm1d(hidden_dim),
            nn.ReLU(),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.network(x)


class BottomNetworkClinical(nn.Module):
    def __init__(self, input_dim: int = 15, hidden_dim: int = 64):
        super().__init__()
        self.network = nn.Sequential(
            nn.Linear(input_dim, 32),
            nn.BatchNorm1d(32),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(32, hidden_dim),
            nn.BatchNorm1d(hidden_dim),
            nn.ReLU(),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.network(x)


class TopNetwork(nn.Module):
    def __init__(self, feature_dims: List[int], num_classes: int = 2):
        super().__init__()
        total_dim = sum(feature_dims)
        self.network = nn.Sequential(
            nn.Linear(total_dim, 256),
            nn.BatchNorm1d(256),
            nn.ReLU(),
            nn.Dropout(0.4),
            nn.Linear(256, 128),
            nn.BatchNorm1d(128),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(128, num_classes),
        )

    def forward(self, *features: torch.Tensor) -> torch.Tensor:
        combined = torch.cat(features, dim=1)
        return self.network(combined)


class SplitNNCoordinator:
    def __init__(self, feature_dims: List[int] = None, num_classes: int = 2):
        self.num_classes = num_classes
        self.feature_dims = feature_dims or [256, 128, 64]
        self.bottom_networks = {
            "ct_images": BottomNetworkCT(hidden_dim=self.feature_dims[0]),
            "serum_markers": BottomNetworkSerum(hidden_dim=self.feature_dims[1]),
            "clinical_indicators": BottomNetworkClinical(hidden_dim=self.feature_dims[2]),
        }
        self.top_network = TopNetwork(self.feature_dims, num_classes)
        self.active_parties = ["ct_images", "serum_markers", "clinical_indicators"]
        self.cached_activations: Dict[str, torch.Tensor] = {}
        self.cached_gradients: Dict[str, torch.Tensor] = {}
        self.current_round = 0

    def get_bottom_network(self, party: str) -> Optional[nn.Module]:
        return self.bottom_networks.get(party)

    def get_top_network(self) -> nn.Module:
        return self.top_network

    def set_active_parties(self, parties: List[str]):
        valid = [p for p in parties if p in self.bottom_networks]
        if not valid:
            logger.warning("No valid parties specified, using all")
            self.active_parties = list(self.bottom_networks.keys())
        else:
            self.active_parties = valid
        logger.info(f"Active parties set to: {self.active_parties}")

    def forward_pass(
        self,
        party_features: Dict[str, torch.Tensor],
    ) -> torch.Tensor:
        activations = {}
        for party in self.active_parties:
            if party in party_features and party in self.bottom_networks:
                with torch.no_grad():
                    act = self.bottom_networks[party](party_features[party])
                    activations[party] = act
                    self.cached_activations[party] = act.detach()

        feature_list = [activations[p] for p in self.active_parties if p in activations]
        if not feature_list:
            raise ValueError("No features provided for active parties")

        output = self.top_network(*feature_list)
        return output

    def compute_bottom_gradients(
        self,
        party: str,
        top_gradients: torch.Tensor,
    ) -> Dict[str, np.ndarray]:
        if party not in self.bottom_networks:
            raise ValueError(f"Unknown party: {party}")

        if party in self.cached_activations:
            self.cached_activations[party].requires_grad_(True)
            self.cached_activations[party].backward(top_gradients)

        bottom_grads = {}
        for name, param in self.bottom_networks[party].named_parameters():
            if param.grad is not None:
                bottom_grads[name] = param.grad.cpu().numpy().copy()

        return bottom_grads

    def get_bottom_model_state(self, party: str) -> Dict[str, np.ndarray]:
        if party not in self.bottom_networks:
            raise ValueError(f"Unknown party: {party}")
        state_dict = self.bottom_networks[party].state_dict()
        return {k: v.cpu().numpy() for k, v in state_dict.items()}

    def set_bottom_model_state(self, party: str, state_dict: Dict[str, np.ndarray]):
        if party not in self.bottom_networks:
            raise ValueError(f"Unknown party: {party}")
        torch_state = {k: torch.from_numpy(v) for k, v in state_dict.items()}
        self.bottom_networks[party].load_state_dict(torch_state)

    def get_top_model_state(self) -> Dict[str, np.ndarray]:
        state_dict = self.top_network.state_dict()
        return {k: v.cpu().numpy() for k, v in state_dict.items()}

    def set_top_model_state(self, state_dict: Dict[str, np.ndarray]):
        torch_state = {k: torch.from_numpy(v) for k, v in state_dict.items()}
        self.top_network.load_state_dict(torch_state)

    def get_all_model_states(self) -> Dict[str, Dict[str, np.ndarray]]:
        states = {}
        for party in self.active_parties:
            states[f"bottom_{party}"] = self.get_bottom_model_state(party)
        states["top"] = self.get_top_model_state()
        return states

    def get_party_feature_dim(self, party: str) -> int:
        dim_map = {
            "ct_images": self.feature_dims[0],
            "serum_markers": self.feature_dims[1],
            "clinical_indicators": self.feature_dims[2],
        }
        return dim_map.get(party, 0)

    def get_party_info(self) -> List[Dict[str, any]]:
        info = []
        for party, network in self.bottom_networks.items():
            param_count = sum(p.numel() for p in network.parameters())
            info.append({
                "party_id": party,
                "feature_type": party,
                "feature_dim": self.get_party_feature_dim(party),
                "parameter_count": param_count,
                "is_active": party in self.active_parties,
            })
        top_params = sum(p.numel() for p in self.top_network.parameters())
        info.append({
            "party_id": "top_network",
            "feature_type": "aggregation",
            "feature_dim": sum(self.feature_dims),
            "parameter_count": top_params,
            "is_active": True,
        })
        return info


splitnn_coordinator = SplitNNCoordinator()
