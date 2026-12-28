# Media tools

Working copies of the tools the reel and news posting runs use. They live on the cloud machine at
`/home/user/tools/` and are saved here so a machine reset does not lose them.

| Folder | What it does |
|---|---|
| `lipsync/` | Talking presenter: Wav2Lip lip sync on CPU, optional HD face restore, and a sync measuring script |
| `north24/card/` | News card (post and story), animated headline reel, feed reader |
| `north24/meme/` | Number meme reel and results poster templates |
| `north24/v3/`, `north24/v6/` | Presenter explainer reel builders |
| `north24/PLAYBOOK.md` | Formats, sourcing rules and the posting recipe |
| `reel/` | Product reel builder and its playbook |
| `photo/` | Black premium product poster |
| `img/` | Official product photo finder |
| `kaggle/` | Notebooks for free GPU runs (InfiniteTalk, Wan 2.2 in ComfyUI) |
| `ohf/` | Caller for the open-higgsfield platform API |

## Restore after a reset

    mkdir -p /home/user/tools && cp -r ops/media-tools/* /home/user/tools/
    cd /home/user/tools/lipsync
    curl -L -o wav2lip.onnx     https://huggingface.co/bluefoxcreation/Wav2lip-Onnx/resolve/main/wav2lip.onnx
    curl -L -o wav2lip_gan.onnx https://huggingface.co/bluefoxcreation/Wav2lip-Onnx/resolve/main/wav2lip_gan.onnx
    curl -L -o gfpgan_1.4.onnx  https://huggingface.co/facefusion/models-3.0.0/resolve/main/gfpgan_1.4.onnx
    curl -L -o yunet.onnx       https://huggingface.co/opencv/face_detection_yunet/resolve/main/face_detection_yunet_2023mar.onnx

## Not stored here

This repository is public, so account ids, page ids and the contact number are replaced with
`<PLACEHOLDERS>`. The real values are in the scheduled tasks' own prompts. Model files, rendered
videos and presenter clips are also left out because of their size.
