"""Read ComfyUI execution graphs from original image metadata."""
import copy
import json
from pathlib import Path

from PIL import Image, UnidentifiedImageError


class ImageWorkflowError(ValueError):
    pass


def _text(value):
    if isinstance(value, bytes):
        if value.startswith(b'ASCII\x00\x00\x00'):
            value=value[8:]
        elif value.startswith(b'UNICODE\x00'):
            value=value[8:].decode('utf-16', errors='replace').rstrip('\x00')
        if isinstance(value, bytes):
            value=value.decode('utf-8',errors='replace').rstrip('\x00')
    return value if isinstance(value,str) and len(value)<=2_000_000 else None


def image_metadata(image):
    if not image:
        raise ImageWorkflowError('请先上传包含 ComfyUI 工作流元数据的原始图片。')
    path=Path(image)
    if path.stat().st_size>100_000_000:
        raise ImageWorkflowError('图片文件超过 100 MB。')
    try:
        with Image.open(path) as source:
            if source.format not in ('PNG','WEBP','JPEG'):
                raise ImageWorkflowError('请上传 PNG、WebP 或 JPEG 原图。')
            values={key:_text(source.info.get(key)) for key in ('prompt','workflow','parameters','positive','negative','positive_prompt','negative_prompt')}
            exif=source.getexif() if source.format!='PNG' or 'exif' in source.info else {}
            entries=list(exif.values())
            if 0x8769 in exif:
                entries+=list(exif.get_ifd(0x8769).values())
            for value in entries:
                text=_text(value)
                if text:
                    for key in values:
                        if text.startswith(key+':'):
                            values[key]=values[key] or text[len(key)+1:].strip()
                    if 'Steps:' in text:
                        values['parameters']=values['parameters'] or text
        with Image.open(path) as source:
            source.verify()
    except (UnidentifiedImageError,OSError,SyntaxError):
        raise ImageWorkflowError('无法读取图片，请上传未损坏的原始图片。') from None
    return values


def image_workflow(image):
    values={key:value for key,value in image_metadata(image).items() if key in ('prompt','workflow')}
    layout=False
    for key in ('prompt','workflow'):
        if not values[key]:
            continue
        try:
            graph=json.loads(values[key])
        except (ValueError,TypeError,RecursionError):
            continue
        if isinstance(graph,dict) and isinstance(graph.get('nodes'),list):
            layout=True
        if isinstance(graph,dict) and 0<len(graph)<=10_000 and all(
            isinstance(node_id,str) and isinstance(node,dict)
            and isinstance(node.get('class_type'),str) and node['class_type'].strip()
            and isinstance(node.get('inputs'),dict) for node_id,node in graph.items()):
            return graph
    if layout:
        raise ImageWorkflowError('图片有编辑器工作流，但缺少可执行的生图数据，无法自动导入。请使用保留完整元数据的原图。')
    if any(values.values()):
        raise ImageWorkflowError('图片中的工作流元数据无效，无法识别。')
    raise ImageWorkflowError('图片没有 ComfyUI 工作流元数据。请使用 ComfyUI 保存的原图，截图或转存图片可能没有元数据。')


def bind_image_resolution(graph, image):
    """Use original output dimensions for a directly decoded Flux 2 latent.

    A ResolutionSelector supplies two linked integers rather than editable
    width/height literals. Only replace those links when the saved image is a
    direct decode of the sole sampler and the selector has no other consumers.
    Other graphs keep their links and require explicit bindings.
    """
    samplers=[node_id for node_id,node in graph.items() if node.get('class_type')=='KSampler']
    if len(samplers)!=1:
        return graph,False
    sampler_id=samplers[0]
    latent_link=graph[sampler_id].get('inputs',{}).get('latent_image')
    if not isinstance(latent_link,list) or len(latent_link)!=2:
        return graph,False
    latent_id=str(latent_link[0])
    latent=graph.get(latent_id,{})
    if latent.get('class_type')!='EmptyFlux2LatentImage':
        return graph,False
    inputs=latent.get('inputs',{})
    width_link,height_link=inputs.get('width'),inputs.get('height')
    if not (isinstance(width_link,list) and isinstance(height_link,list)
            and len(width_link)==len(height_link)==2
            and width_link[1]==0 and height_link[1]==1
            and str(width_link[0])==str(height_link[0])):
        return graph,False
    selector_id=str(width_link[0])
    selector=graph.get(selector_id,{})
    if selector.get('class_type')!='ResolutionSelector':
        return graph,False
    consumers={(node_id,name,link[1]) for node_id,node in graph.items()
        for name,link in node.get('inputs',{}).items()
        if isinstance(link,list) and len(link)==2 and str(link[0])==selector_id}
    if consumers!={(latent_id,'width',0),(latent_id,'height',1)}:
        return graph,False
    outputs=[node for node in graph.values() if node.get('class_type')=='SaveImage']
    if not outputs:
        return graph,False
    for output in outputs:
        image_link=output.get('inputs',{}).get('images')
        if not isinstance(image_link,list) or len(image_link)!=2 or image_link[1]!=0:
            return graph,False
        decode=graph.get(str(image_link[0]),{})
        samples=decode.get('inputs',{}).get('samples')
        if (decode.get('class_type') not in ('VAEDecode','VAEDecodeTiled')
                or not isinstance(samples,list) or len(samples)!=2
                or str(samples[0])!=sampler_id or samples[1]!=0):
            return graph,False
    with Image.open(image) as source:
        width,height=source.size
    if any(size<64 or size>4096 or size%16 for size in (width,height)):
        return graph,False
    runnable=copy.deepcopy(graph)
    runnable[latent_id]['inputs'].update(width=width,height=height)
    return runnable,True
