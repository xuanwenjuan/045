import torch
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms
import numpy as np
from PIL import Image
from typing import Tuple


class SimulatedLungNoduleDataset(Dataset):
    def __init__(self, size: int = 100, image_size: int = 224, seed: int = None):
        self.size = size
        self.image_size = image_size

        if seed is not None:
            np.random.seed(seed)
            torch.manual_seed(seed)

        self.images = []
        self.labels = []

        for _ in range(size):
            label = np.random.randint(0, 2)
            image = self._generate_simulated_image(label)
            self.images.append(image)
            self.labels.append(label)

        self.transform = transforms.Compose([
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
        ])

    def _generate_simulated_image(self, label: int) -> np.ndarray:
        image = np.random.normal(0.3, 0.1, (self.image_size, self.image_size)).astype(np.float32)

        if label == 1:
            center_x = np.random.randint(50, self.image_size - 50)
            center_y = np.random.randint(50, self.image_size - 50)
            radius = np.random.randint(10, 30)

            y, x = np.ogrid[:self.image_size, :self.image_size]
            dist_from_center = np.sqrt((x - center_x) ** 2 + (y - center_y) ** 2)

            nodule = np.exp(-((dist_from_center - radius) ** 2) / (2 * 10 ** 2))
            nodule = nodule * 0.6
            image = image + nodule

        image = np.clip(image, 0, 1)
        image = (image * 255).astype(np.uint8)
        return image

    def __len__(self) -> int:
        return self.size

    def __getitem__(self, idx: int) -> Tuple[torch.Tensor, int]:
        image = self.images[idx]
        label = self.labels[idx]

        image_pil = Image.fromarray(image).convert('RGB')
        image_tensor = self.transform(image_pil)

        return image_tensor, label


def create_data_loaders(
    dataset_size: int = 100,
    batch_size: int = 16,
    seed: int = None
) -> Tuple[DataLoader, DataLoader]:
    train_size = int(dataset_size * 0.8)
    test_size = dataset_size - train_size

    train_dataset = SimulatedLungNoduleDataset(size=train_size, seed=seed)
    test_dataset = SimulatedLungNoduleDataset(size=test_size, seed=seed + 1 if seed else None)

    train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True)
    test_loader = DataLoader(test_dataset, batch_size=batch_size, shuffle=False)

    return train_loader, test_loader
