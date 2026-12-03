---
layout: card
title: 'Waveshare PCIe-TO-SATA-4P'
picture: "/images/storage-waveshare-pcie-to-sata-4p.jpg"
functionality_cm4: 'Partial'
functionality_pi5: 'Untested'
driver_required: 'Yes'
github_issue: 'https://github.com/geerlingguy/raspberry-pi-pcie-devices/issues/558'
buy_link: https://www.amazon.com/dp/B0B6WQFYC7
videos: []
---

The Waveshare PCIe-TO-SATA-4P is available on Amazon and includes 4 power outputs with all the SATA cables and brass standoffs to attach to a CM4 carrier board. The CM4 recognizes the chipset as ASM1061, but the driver can crash the kernel on boot depending on which ports are plugged in (ports 4/3 boot only ~1/3 of the time; port 1 boots most of the time) — it appears to be an enumeration bug with a number of PCIe errors on boot. Once running it is rock solid, sustaining 350 MiB/s reads all day.
