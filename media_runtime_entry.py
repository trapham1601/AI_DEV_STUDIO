"""Runs only inside the managed Python media environment, not the main app."""
import json
import sys
from pathlib import Path


def main():
    d = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
    import torch
    from diffusers import StableDiffusionPipeline, AudioLDMPipeline, DiffusionPipeline
    kind = d['kind']
    gpu = torch.cuda.is_available() and not d['cpu']
    dtype = torch.float16 if gpu else torch.float32
    cls = {'image':StableDiffusionPipeline, 'audio':AudioLDMPipeline, 'video':DiffusionPipeline}[kind]
    kwargs = {'torch_dtype':dtype, 'use_safetensors':True, 'local_files_only':True}
    if kind == 'video':
        kwargs['variant'] = 'fp16'
    print('Loading '+d['model']+' on '+('CUDA' if gpu else 'CPU'), flush=True)
    try:
        pipe = cls.from_pretrained(d['model'], **kwargs)
    except OSError:
        if d['offline']:
            raise
        import shutil
        if shutil.disk_usage(Path(d['out']).parent).free<20*1024**3:
            raise RuntimeError('Insufficient disk space to download media model')
        kwargs['local_files_only'] = False
        print('Downloading required model weights (first use or incomplete cache).', flush=True)
        pipe = cls.from_pretrained(d['model'], **kwargs)
    if gpu:
        pipe.enable_model_cpu_offload()
    else:
        pipe.to('cpu')
    if hasattr(pipe, 'enable_attention_slicing'):
        pipe.enable_attention_slicing()
    if hasattr(pipe, 'enable_vae_slicing'):
        pipe.enable_vae_slicing()
    prompt = d['prompt']
    out = d['out']
    with torch.inference_mode():
        if kind == 'image':
            pipe(prompt, height=512, width=512, num_inference_steps=24).images[0].save(out)
        elif kind == 'audio':
            from scipy.io.wavfile import write
            import numpy as np
            a = pipe(prompt, audio_length_in_s=5.0, num_inference_steps=25).audios[0]
            write(out, 16000, np.asarray(a, dtype=np.float32))
        else:
            from diffusers.utils import export_to_video
            frames = pipe(prompt, num_inference_steps=20, height=256, width=256, num_frames=16).frames[0]
            export_to_video(frames, output_video_path=out, fps=8)
    print('Output saved: '+out, flush=True)
if __name__ == '__main__':
    main()
