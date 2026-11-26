"""Bind known parts of ComfyUI image execution graphs without guessing node roles."""

import math
import re

from .models import Binding
from .workflow_bypass import is_link


SAMPLERS = {
    "KSampler", "KSamplerAdvanced", "ImpactKSamplerBasicPipe",
    "SamplerCustom", "SamplerCustomAdvanced",
}
IMAGE_LATENTS = {"EmptyLatentImage", "EmptySD3LatentImage", "EmptyFlux2LatentImage"}
TEXT_PRIMITIVES = {"PrimitiveString", "PrimitiveStringMultiline"}
STRING_INPUTS = {
    "StringConcatenate": ("string_a", "string_b"),
    "StringTrim": ("string",),
    "StringFunction|pysssss": ("text_a", "text_b", "text_c"),
}
SCALAR_INPUTS = {
    **dict.fromkeys(TEXT_PRIMITIVES | {"PrimitiveInt", "PrimitiveFloat", "PrimitiveBoolean"}, "value"),
    "INTConstant": "value", "FloatConstant": "value", "StringConstant": "value",
    "Seed (rgthree)": "seed",
}
WORKFLOW_SUMMARY_NODES = SAMPLERS | IMAGE_LATENTS | {
    "ResolutionSelector", "RandomNoise", "BasicScheduler", "SDTurboScheduler",
    "CFGGuider", "BasicGuider", "KSamplerSelect", "ToBasicPipe", "SaveImage",
}
VIDEO_OUTPUTS = {
    "VHS_VideoCombine", "SaveVideo", "SaveAnimatedWEBP", "SaveAnimatedPNG",
    "gosick_233_MiniMaxH3ConditionalFirstPassSaveVideo", "gosick_233_MiniMaxH3ConditionalSaveVideo",
}


def inputs_for(graph, node_id):
    return graph.get(node_id, {}).get("inputs", {})


def upstream_nodes(graph, starts):
    seen, pending = set(), list(starts)
    while pending:
        node_id = pending.pop()
        if node_id in seen or node_id not in graph:
            continue
        seen.add(node_id)
        pending.extend(link[0] for link in inputs_for(graph, node_id).values() if is_link(link))
    return seen


def selected_text_input(graph, node_id):
    inputs = inputs_for(graph, node_id)
    index = workflow_value(graph, inputs.get("index"))
    if type(index) is int and 0 <= index <= 9 and f"text{index}" in inputs:
        return f"text{index}"
    return None


def resolution_dimensions(inputs):
    ratio, pixels, multiple = (inputs.get(key) for key in ("aspect_ratio", "megapixels", "multiple"))
    match = re.fullmatch(r"(\d+):(\d+)(?: \([^)]*\))?", ratio) if isinstance(ratio, str) else None
    if not match or type(pixels) not in (int, float) or not 0.1 <= pixels <= 16:
        return None
    if type(multiple) is not int or not 8 <= multiple <= 128:
        return None
    width, height = map(int, match.groups())
    if not 1 <= width <= 32 or not 1 <= height <= 32:
        return None
    # ResolutionSelector uses binary megapixels and rounds to the configured block.
    scale = math.sqrt(pixels * 1024**2 / (width * height))
    return tuple(round(side * scale / multiple) * multiple for side in (width, height))


def workflow_value(graph, value, seen=frozenset()):
    """Resolve only deterministic values produced by recognized utility nodes."""
    if not isinstance(value, (list, dict)):
        return value
    if not is_link(value) or value[0] in seen:
        return None
    node_id, slot = value
    node = graph.get(node_id, {})
    kind, inputs = node.get("class_type"), node.get("inputs", {})
    seen = seen | {node_id}

    def resolve(item):
        return workflow_value(graph, item, seen)

    if kind == "ResolutionSelector" and slot in (0, 1):
        dimensions = resolution_dimensions({key: resolve(item) for key, item in inputs.items()
                                           if key in ("aspect_ratio", "megapixels", "multiple")})
        return dimensions[slot] if dimensions else None
    if slot != 0:
        return None
    if kind in SCALAR_INPUTS:
        fields = (SCALAR_INPUTS[kind], "int", "float", "string")
        return resolve(next((inputs[key] for key in fields if key in inputs), None))
    if kind in ("Reroute", "Reroute (rgthree)") and len(inputs) == 1:
        return resolve(next(iter(inputs.values())))
    if kind == "ComfySwitchNode":
        state = resolve(inputs.get("switch"))
        return resolve(inputs.get("on_true" if state else "on_false")) if type(state) is bool else None
    if kind == "easy textIndexSwitch":
        index = resolve(inputs.get("index"))
        return resolve(inputs.get(f"text{index}")) if type(index) is int and 0 <= index <= 9 else None
    if kind == "StringTrim":
        text = resolve(inputs.get("string"))
        mode = resolve(inputs.get("mode", "Both"))
        if isinstance(text, str):
            if mode == "Both":
                return text.strip()
            if mode == "Left":
                return text.lstrip()
            if mode == "Right":
                return text.rstrip()
        return None
    if kind == "StringConcatenate":
        left, right, delimiter = (resolve(inputs.get(key, "")) for key in ("string_a", "string_b", "delimiter"))
        return delimiter.join((left, right)) if all(isinstance(part, str) for part in (left, right, delimiter)) else None
    return None


def valid_binding_value(value, kind):
    if kind == "integer":
        return type(value) is int
    if kind == "number":
        return type(value) in (int, float)
    return isinstance(value, str)


def bind_input(graph, node_id, name, kind, *, linked_text=False, linked_resolution=False):
    inputs = inputs_for(graph, node_id)
    if name not in inputs:
        return None
    value = inputs[name]
    if not valid_binding_value(value, kind) and not (is_link(value) and (linked_text or linked_resolution)):
        return None
    return Binding(node_id=node_id, class_type=graph[node_id]["class_type"], input=name,
                   value_type=kind, replace_text_link=linked_text, replace_resolution_link=linked_resolution)


def scalar_binding(graph, node_id, name, kind):
    binding = bind_input(graph, node_id, name, kind)
    value = inputs_for(graph, node_id).get(name)
    if binding or not is_link(value) or value[1] != 0:
        return binding
    source = graph.get(value[0], {})
    field = SCALAR_INPUTS.get(source.get("class_type"))
    return bind_input(graph, value[0], field, kind) if field else None


def prompt_source(graph, connection, role, seen=frozenset()):
    if not is_link(connection) or connection[0] in seen:
        return None
    node_id, slot = connection
    node = graph.get(node_id, {})
    kind, inputs = node.get("class_type"), node.get("inputs", {})
    seen = seen | {node_id}
    if kind == "CLIPTextEncode" and slot == 0:
        value = inputs.get("text")
        if not is_link(value):
            return bind_input(graph, node_id, "text", "string")
        switches, pending, visited = set(), [value], set()
        while pending:
            link = pending.pop()
            if not is_link(link) or link[1] != 0 or link[0] in visited:
                continue
            source_id = link[0]
            visited.add(source_id)
            source_kind = graph.get(source_id, {}).get("class_type")
            source_inputs = inputs_for(graph, source_id)
            if source_kind == "easy textIndexSwitch":
                # A three-way content selector is distinct from a two-way
                # toggle of appended model trigger words.
                count = sum(re.fullmatch(r"text\d", name) is not None for name in source_inputs)
                if source_id == value[0] or count >= 3:
                    switches.add(source_id)
            elif source_kind in STRING_INPUTS:
                if source_kind != "StringFunction|pysssss" or source_inputs.get("action") == "append":
                    pending.extend(source_inputs.get(key) for key in STRING_INPUTS[source_kind])
        if len(switches) == 1:
            switch_id = next(iter(switches))
            field = selected_text_input(graph, switch_id)
            return bind_input(graph, switch_id, field, "string", linked_text=True) if field else None
        primitive = graph.get(value[0], {}).get("class_type")
        if value[1] == 0 and primitive in TEXT_PRIMITIVES:
            return bind_input(graph, value[0], "value", "string")
        if not switches and isinstance(workflow_value(graph, value), str):
            return bind_input(graph, node_id, "text", "string", linked_text=True)
        return None
    if kind == "ControlNetApplyAdvanced" and slot == (0 if role == "positive" else 1):
        return prompt_source(graph, inputs.get(role), role, seen)
    if slot == 0 and kind in {"ControlNetApply", "FluxGuidance", "ConditioningSetArea",
                              "ConditioningSetMask", "ConditioningSetTimestepRange"}:
        return prompt_source(graph, inputs.get("conditioning"), role, seen)
    return None


def fixed_negative(graph, connection):
    return is_link(connection) and connection[1] == 0 and graph.get(connection[0], {}).get("class_type") == "ConditioningZeroOut"


def initial_latent(graph, link, seen=frozenset()):
    if not is_link(link) or link[0] in seen:
        return None
    node_id, slot = link
    if slot != 0:
        return None
    node = graph.get(node_id, {})
    kind, inputs = node.get("class_type"), node.get("inputs", {})
    if kind in IMAGE_LATENTS:
        return node_id
    if kind == "ComfySwitchNode":
        state = workflow_value(graph, inputs.get("switch"))
        if type(state) is bool:
            return initial_latent(graph, inputs.get("on_true" if state else "on_false"), seen | {node_id})
    return None


def input_origin(graph, link, kinds):
    if not is_link(link) or link[1] != 0:
        return None
    return link[0] if graph.get(link[0], {}).get("class_type") in kinds else None


def infer_bindings(graph):
    outputs = [key for key, node in graph.items() if node["class_type"] == "SaveImage"]
    if not outputs:
        if any(node["class_type"] in VIDEO_OUTPUTS for node in graph.values()):
            raise ValueError("VIDEO_WORKFLOW_IMAGE_OUTPUT_REQUIRED")
        raise ValueError("SAVEIMAGE_OUTPUT_REQUIRED")

    reachable = upstream_nodes(graph, outputs)
    samplers = {key for key in reachable if graph[key]["class_type"] in SAMPLERS}
    roots = [key for key in samplers if not (
        is_link(link := inputs_for(graph, key).get("latent_image")) and
        upstream_nodes(graph, [link[0]]) & samplers
    )]
    if len(roots) != 1:
        raise ValueError("COMPLEX_WORKFLOW_NEEDS_MANUAL_BINDINGS")
    outputs = [output for output in outputs if upstream_nodes(graph, [output]) & samplers]
    root = roots[0]
    kind, inputs = graph[root]["class_type"], inputs_for(graph, root)
    bindings = {}

    def add(field, binding):
        if binding is not None:
            bindings[field] = [binding]

    conditioning = inputs
    if kind == "ImpactKSamplerBasicPipe":
        pipe = input_origin(graph, inputs.get("basic_pipe"), {"ToBasicPipe"})
        if not pipe:
            raise ValueError("COMPLEX_CONDITIONING_NEEDS_MANUAL_BINDINGS")
        conditioning = inputs_for(graph, pipe)
    elif kind == "SamplerCustomAdvanced":
        guider = input_origin(graph, inputs.get("guider"), {"CFGGuider", "BasicGuider"})
        if not guider:
            raise ValueError("COMPLEX_CONDITIONING_NEEDS_MANUAL_BINDINGS")
        conditioning = inputs_for(graph, guider)
        if graph[guider]["class_type"] == "BasicGuider":
            conditioning = {"positive": conditioning.get("conditioning")}
        add("cfg", scalar_binding(graph, guider, "cfg", "number"))
        add("seed", scalar_binding(graph, input_origin(graph, inputs.get("noise"), {"RandomNoise"}),
                                   "noise_seed", "integer"))
    if kind != "SamplerCustomAdvanced":
        add("cfg", scalar_binding(graph, root, "cfg", "number"))
        seed = "noise_seed" if kind in {"KSamplerAdvanced", "SamplerCustom"} else "seed"
        add("seed", scalar_binding(graph, root, seed, "integer"))
    if kind in {"SamplerCustom", "SamplerCustomAdvanced"}:
        sampler = input_origin(graph, inputs.get("sampler"), {"KSamplerSelect"})
        scheduler = input_origin(graph, inputs.get("sigmas"), {"BasicScheduler", "SDTurboScheduler"})
    else:
        sampler = scheduler = root
    add("sampler", scalar_binding(graph, sampler, "sampler_name", "string"))
    add("steps", scalar_binding(graph, scheduler, "steps", "integer"))
    add("scheduler", scalar_binding(graph, scheduler, "scheduler", "string"))

    for role in ("positive", "negative"):
        connection = conditioning.get(role)
        if role == "negative" and ("negative" not in conditioning or fixed_negative(graph, connection)):
            continue
        binding = prompt_source(graph, connection, role)
        if binding is None:
            raise ValueError("COMPLEX_CONDITIONING_NEEDS_MANUAL_BINDINGS")
        add(role, binding)

    latent = initial_latent(graph, inputs.get("latent_image"))
    if latent is None:
        raise ValueError("LATENT_NEEDS_MANUAL_BINDINGS")
    for field in ("width", "height"):
        value = inputs_for(graph, latent).get(field)
        dimension = workflow_value(graph, value)
        if type(dimension) is not int:
            raise ValueError("LATENT_NEEDS_MANUAL_BINDINGS")
        add(field, bind_input(graph, latent, field, "integer", linked_resolution=is_link(value)))
    add("batch_size", scalar_binding(graph, latent, "batch_size", "integer"))

    if not {"positive", "seed", "batch_size"} <= bindings.keys():
        raise ValueError("MANUAL_BINDINGS_REQUIRED")
    prefixes = [bind_input(graph, key, "filename_prefix", "string") for key in outputs]
    if any(prefix is None for prefix in prefixes):
        raise ValueError("MANUAL_BINDINGS_REQUIRED")
    bindings["filename_prefix"] = prefixes

    targets = [(binding.node_id, binding.input) for group in bindings.values() for binding in group]
    if len(set(targets)) != len(targets):
        raise ValueError("WORKFLOW_BINDING_CONFLICT")
    return bindings, outputs
