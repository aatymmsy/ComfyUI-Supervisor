import copy
import json

import pytest

from supervisor.models import Params, PromptPlan
from supervisor.setup import infer_workflow, save_workflow_graph, workflow_defaults


COMFY_ADDRESS = "http://127.0.0.1:8188"


def node(kind, *, title="", **inputs):
    value = {"class_type": kind, "inputs": inputs}
    if title:
        value["_meta"] = {"title": title}
    return value


def example_graph(service):
    path = service.project_root / "workflows" / "example-api.json"
    return json.loads(path.read_text(encoding="utf-8"))


def plan(**parameters):
    return PromptPlan(
        group_id="g", positive="new image subject", negative="new exclusions",
        params=Params(**parameters), reason="workflow adapter regression",
    )


def test_advanced_sampler_and_named_prompt_modes_keep_lora_prefix(service):
    graph = example_graph(service)
    sampler = graph["3"]["inputs"]
    sampler["noise_seed"] = sampler.pop("seed")
    sampler.pop("denoise")
    sampler.update(add_noise="enable", start_at_step=0, end_at_step=10000,
                   return_with_leftover_noise="disable")
    graph["3"]["class_type"] = "KSamplerAdvanced"
    graph.update({
        "prefix": node("PrimitiveStringMultiline", value="local_style_trigger"),
        "no_extra_trigger": node("PrimitiveStringMultiline", value=""),
        "extra_trigger": node("PrimitiveStringMultiline", value="additional_lora_trigger"),
        "trigger_mode": node("easy textIndexSwitch", title="额外 LoRA 触发词",
                             index=0, text0=["no_extra_trigger", 0], text1=["extra_trigger", 0]),
        "random": node("PrimitiveStringMultiline", value="random branch"),
        "caption": node("PrimitiveStringMultiline", value="caption branch"),
        "manual": node("PrimitiveStringMultiline", value="original image subject"),
        "mode": node("easy textIndexSwitch", title="模式切换 · 0 随机 / 1 反推 / 2 自定义",
                     index=2, text0=["random", 0], text1=["caption", 0], text2=["manual", 0]),
        "combined": node("StringFunction|pysssss", action="append", tidy_tags="yes",
                         text_a=["trigger_mode", 0], text_b=["prefix", 0], text_c=["mode", 0]),
        "resolution": node("ResolutionSelector", aspect_ratio="2:3 (Portrait Photo)",
                           megapixels=0.96, multiple=64),
    })
    graph["6"]["inputs"]["text"] = ["combined", 0]
    graph["5"]["inputs"].update(width=["resolution", 0], height=["resolution", 1])
    loras = [{"name": "style.safetensors", "strength": 0.8, "active": True},
             {"name": "lighting.safetensors", "strength": 0.3, "active": False}]
    graph["lora_manager"] = node("Lora Loader (LoraManager)", model=["4", 0], clip=["4", 1], loras=loras)
    sampler["model"] = ["lora_manager", 0]

    save_workflow_graph(service, graph, COMFY_ADDRESS)
    defaults = workflow_defaults(service)
    assert (defaults["width"], defaults["height"]) == (832, 1216)
    assert defaults["seed"] == 42

    original_size = service.comfy.graph(plan(width=832, height=1216, seed=209, steps=24), "first")
    assert original_size["3"]["inputs"]["noise_seed"] == 209
    assert original_size["lora_manager"]["inputs"]["loras"] == {"__value__": loras}
    assert original_size["3"]["inputs"]["model"] == ["lora_manager", 0]
    assert original_size["3"]["inputs"]["steps"] == 24
    assert original_size["5"]["inputs"]["width"] == ["resolution", 0]
    assert original_size["5"]["inputs"]["height"] == ["resolution", 1]
    assert original_size["6"]["inputs"]["text"] == ["combined", 0]
    assert original_size["combined"] == graph["combined"]
    assert original_size["prefix"] == graph["prefix"]
    assert original_size["trigger_mode"] == graph["trigger_mode"]
    assert original_size["mode"]["inputs"]["index"] == 2
    assert original_size["mode"]["inputs"]["text0"] == ["random", 0]
    assert original_size["mode"]["inputs"]["text1"] == ["caption", 0]
    selected = original_size["mode"]["inputs"]["text2"]
    if isinstance(selected, list):
        selected = original_size[selected[0]]["inputs"]["value"]
    assert selected == "new image subject"

    new_size = service.comfy.graph(plan(width=768, height=1024, seed=210), "second")
    assert new_size["5"]["inputs"]["width"] == 768
    assert new_size["5"]["inputs"]["height"] == 1024
    saved = service.project_root / service.workflow.workflow_api_json
    assert json.loads(saved.read_text(encoding="utf-8")) == graph


def test_impact_basic_pipe_and_linked_seed_keep_output_branches(service):
    graph = example_graph(service)
    graph["3"]["class_type"] = "ImpactKSamplerBasicPipe"
    sampler = graph["3"]["inputs"]
    graph["pipe"] = node(
        "ToBasicPipe", model=sampler.pop("model"), clip=["4", 1], vae=["4", 2],
        positive=sampler.pop("positive"), negative=sampler.pop("negative"),
    )
    graph["seed"] = node("Seed (rgthree)", seed=95317)
    sampler.update(seed=["seed", 0], basic_pipe=["pipe", 0])
    graph["8"]["inputs"].update(samples=["3", 1], vae=["3", 2])
    graph["resizer"] = node("ImageScaleBy", image=["8", 0], upscale_method="lanczos", scale_by=2.0)
    graph["large"] = node("SaveImage", images=["resizer", 0], filename_prefix="upscaled")
    graph.update({
        "random_tags": node("Raffle", seed=61254),
        "trimmed_tags": node("StringTrim", string=["random_tags", 0], mode="Both"),
        "caption": node("PrimitiveStringMultiline", value="caption branch"),
        "manual": node("PrimitiveStringMultiline", value="manual branch"),
        "mode": node("easy textIndexSwitch", title="模式切换 · 0 随机 / 1 反推 / 2 自定义",
                     index=0, text0=["trimmed_tags", 0], text1=["caption", 0], text2=["manual", 0]),
        "trigger_off": node("PrimitiveStringMultiline", value=""),
        "trigger_on": node("PrimitiveStringMultiline", value="optional_model_trigger"),
        "trigger_mode": node("easy textIndexSwitch", title="额外 LoRA 触发词",
                             index=0, text0=["trigger_off", 0], text1=["trigger_on", 0]),
        "prefix": node("StringConcatenate", string_a=["trigger_mode", 0],
                       string_b="local_style_trigger", delimiter=", "),
        "combined": node("StringConcatenate", string_a=["prefix", 0], string_b=["mode", 0], delimiter=", "),
        "automatic_size": node("PrimitiveBoolean", value=True),
        "resolution": node("ResolutionSelector", aspect_ratio="4:3 (Standard)", megapixels=1.0, multiple=16),
        "manual_width": node("PrimitiveInt", value=768),
        "manual_height": node("PrimitiveInt", value=512),
        "width_switch": node("ComfySwitchNode", switch=["automatic_size", 0],
                             on_true=["resolution", 0], on_false=["manual_width", 0]),
        "height_switch": node("ComfySwitchNode", switch=["automatic_size", 0],
                              on_true=["resolution", 1], on_false=["manual_height", 0]),
    })
    graph["6"]["inputs"]["text"] = ["combined", 0]
    graph["5"]["inputs"].update(width=["width_switch", 0], height=["height_switch", 0])

    save_workflow_graph(service, graph, COMFY_ADDRESS)
    defaults = workflow_defaults(service)
    assert defaults["seed"] == 95317
    assert (defaults["width"], defaults["height"]) == (1184, 880)
    assert set(service.workflow.output_nodes) == {"9", "large"}

    submitted = service.comfy.graph(plan(seed=522, steps=19, cfg=2.5, width=1184, height=880), "pipe")
    assert submitted["seed"]["inputs"]["seed"] == 522
    assert submitted["3"]["inputs"]["seed"] == ["seed", 0]
    assert submitted["3"]["inputs"]["basic_pipe"] == ["pipe", 0]
    assert submitted["3"]["inputs"]["steps"] == 19
    assert submitted["3"]["inputs"]["cfg"] == 2.5
    assert submitted["6"]["inputs"]["text"] == ["combined", 0]
    assert submitted["prefix"] == graph["prefix"]
    assert submitted["trigger_mode"] == graph["trigger_mode"]
    assert submitted["mode"]["inputs"]["index"] == 0
    assert submitted["mode"]["inputs"]["text0"] == "new image subject"
    assert submitted["mode"]["inputs"]["text1"] == ["caption", 0]
    assert submitted["mode"]["inputs"]["text2"] == ["manual", 0]
    assert submitted["5"]["inputs"]["width"] == ["width_switch", 0]
    assert submitted["5"]["inputs"]["height"] == ["height_switch", 0]
    assert submitted["7"]["inputs"]["text"] == "new exclusions"
    assert submitted["resizer"] == graph["resizer"]
    assert all(submitted[key]["inputs"]["filename_prefix"] == "supervisor/pipe" for key in ("9", "large"))


def test_cascaded_refiner_keeps_its_settings_and_ignores_orphan_sampler(service):
    graph = example_graph(service)
    graph["resized"] = node("LatentUpscale", samples=["3", 0], upscale_method="nearest-exact",
                            width=1280, height=1280, crop="disabled")
    graph["refiner"] = copy.deepcopy(graph["3"])
    graph["refiner"]["inputs"].update(latent_image=["resized", 0], seed=84, steps=9, cfg=2.5, denoise=0.24)
    graph["8"]["inputs"]["samples"] = ["refiner", 0]
    graph["orphan"] = copy.deepcopy(graph["3"])

    save_workflow_graph(service, graph, COMFY_ADDRESS)
    submitted = service.comfy.graph(plan(seed=112, steps=31, cfg=4.5), "cascade")
    assert submitted["3"]["inputs"]["seed"] == 112
    assert submitted["3"]["inputs"]["steps"] == 31
    assert submitted["3"]["inputs"]["cfg"] == 4.5
    assert submitted["resized"] == graph["resized"]
    assert submitted["refiner"] == graph["refiner"]


def test_two_independent_saved_image_branches_require_explicit_bindings(service):
    graph = example_graph(service)
    graph["other-latent"] = node("EmptyLatentImage", width=896, height=640, batch_size=1)
    graph["other-prompt"] = node("CLIPTextEncode", clip=["4", 1], text="another image subject")
    graph["other-sampler"] = copy.deepcopy(graph["3"])
    graph["other-sampler"]["inputs"].update(latent_image=["other-latent", 0], positive=["other-prompt", 0])
    graph["other-decode"] = node("VAEDecode", samples=["other-sampler", 0], vae=["4", 2])
    graph["other-output"] = node("SaveImage", images=["other-decode", 0], filename_prefix="independent")

    with pytest.raises(ValueError, match="COMPLEX_WORKFLOW_NEEDS_MANUAL_BINDINGS"):
        infer_workflow(graph, "workflows/ambiguous.json", COMFY_ADDRESS)

def test_modular_sampler_patches_noise_guidance_scheduler_and_select_node(service):
    graph = example_graph(service)
    graph.update({
        "3": node("SamplerCustomAdvanced", noise=["noise", 0], guider=["guider", 0],
                  sampler=["sampler", 0], sigmas=["scheduler", 0], latent_image=["5", 0]),
        "noise": node("RandomNoise", noise_seed=73),
        "guider": node("CFGGuider", model=["4", 0], positive=["6", 0], negative=["7", 0], cfg=4.0),
        "sampler": node("KSamplerSelect", sampler_name="euler"),
        "scheduler": node("BasicScheduler", model=["4", 0], scheduler="normal", steps=20, denoise=0.85),
    })

    save_workflow_graph(service, graph, COMFY_ADDRESS)
    submitted = service.comfy.graph(plan(seed=93, steps=14, cfg=3.5, sampler="euler_ancestral",
                                         scheduler="simple"), "modular")
    assert submitted["3"] == graph["3"]
    assert submitted["noise"]["inputs"]["noise_seed"] == 93
    assert submitted["guider"]["inputs"]["cfg"] == 3.5
    assert submitted["sampler"]["inputs"]["sampler_name"] == "euler_ancestral"
    assert submitted["scheduler"]["inputs"] == {"model": ["4", 0], "scheduler": "simple", "steps": 14, "denoise": 0.85}
    assert submitted["6"]["inputs"]["text"] == "new image subject"
    assert submitted["7"]["inputs"]["text"] == "new exclusions"
