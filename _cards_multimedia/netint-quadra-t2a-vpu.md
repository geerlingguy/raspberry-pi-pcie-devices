---
layout: card
title: "NETINT Quadra T2A VPU (Video Processing Unit)"
picture: "/images/multimedia-netint-quadra-t2a.jpg"
functionality_cm4: "Untested"
functionality_pi5: "Full"
driver_required: "Yes"
github_issue: "https://github.com/geerlingguy/raspberry-pi-pcie-devices/issues/826"
buy_link: "https://netint.com/products/quadra-t2a-vpu/"
videos:
  - https://www.youtube.com/watch?v=EQ_UPjYUFNU
---
The [NETINT Quadra T2A](https://netint.com/products/quadra-t2a-vpu/) is a hardware video transcoding card (AV1, HEVC, H.264, and JPEG encode, plus scaling and AI engines). It shows up as an NVMe device and uses the in-kernel `nvme` driver, but needs NETINT's `libxcoder` and FFmpeg fork to do any transcoding.

## Raspberry Pi 5

Tested on a Compute Module 5. The card uses two chips that require x4x4 bifurcation, so only one of the two chips is accessible on the Pi. The link runs at PCIe Gen 3 x1 after adding `dtparam=pciex1_gen=3` to `/boot/firmware/config.txt`.

To get it working:

  1. Build [`netint_libxcoder`](https://github.com/NETINT-Technologies/netint_libxcoder) at a version compatible with the card's firmware (`v5.3.1` worked with this card's firmware; newer versions refuse to initialize it), then run `sudo init_rsrc`.
  2. Build [`netint_ffmpeg`](https://github.com/NETINT-Technologies/netint_ffmpeg) at the matching version. GCC 14 needs two small source patches and `ECFLAGS="-Wno-error=incompatible-pointer-types -Wno-error=int-conversion"` (see the linked issue).

Decoding a 4K Big Buck Bunny file and encoding 1080p and 720p H.264 outputs at the same time runs at about 140 fps (4.6x realtime), with the card far from saturated. Running four of those jobs in parallel nearly maxes out the decoder and scaler.

The card's case is one big heatsink and gets hot; a small USB fan blowing alongside it keeps it under 50°C.

There's a drag-and-drop web UI for transcoding on the card in [`extras/quadra-transcoder`](https://github.com/geerlingguy/raspberry-pi-pcie-devices/tree/master/extras/quadra-transcoder).

See the linked GitHub issue for more details.
