"""Read-only runtime inspection; does not import remote model code."""
import importlib.util
import json
import platform
from importlib.metadata import PackageNotFoundError, version


def main():
    result = {"python": platform.python_version(), "packages": {}, "classes": {}}
    for name in ("torch", "transformers", "huggingface-hub", "diffusers", "accelerate"):
        try:
            result["packages"][name] = version(name)
        except PackageNotFoundError:
            result["packages"][name] = None
    if importlib.util.find_spec("torch"):
        import torch
        result["cuda_available"] = torch.cuda.is_available()
        if result["cuda_available"]:
            result["gpu"] = torch.cuda.get_device_name(0)
            result["cuda_probe"] = float(torch.ones(8, device="cuda").sum().item())
    if importlib.util.find_spec("transformers"):
        import transformers
        for name in ("Qwen3_5ForConditionalGeneration", "Gemma4ForConditionalGeneration",
                     "AutoModelForMultimodalLM"):
            try:
                result["classes"][name] = getattr(transformers, name) is not None
            except Exception as exc:
                result["classes"][name] = {"error": str(exc)}
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
