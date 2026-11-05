import torch

print("=" * 50)
print("HUMAN MONITORING SYSTEM - GPU TEST")
print("=" * 50)

print("PyTorch Version:", torch.__version__)
print("CUDA Runtime:", torch.version.cuda)
print("CUDA Available:", torch.cuda.is_available())

if torch.cuda.is_available():

    print("GPU Name:", torch.cuda.get_device_name(0))

    device = torch.device("cuda:0")

    a = torch.rand(3000, 3000, device=device)
    b = torch.rand(3000, 3000, device=device)

    result = torch.matmul(a, b)

    torch.cuda.synchronize()

    print("Matrix multiplication:", result.shape)
    print("GPU Test: SUCCESS")

else:
    print("GPU Test: FAILED")