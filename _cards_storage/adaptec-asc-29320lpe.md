---
layout: card
title: "Adaptec ASC-29320LPE Ultra320 SCSI (PCI-X behind a PLX PEX 8114 bridge)"
picture: "/images/storage-adaptec-asc-29320lpe.jpg"
functionality_cm4: "Untested"
functionality_pi5: "Partial"
driver_required: "Yes"
github_issue: "https://github.com/geerlingguy/raspberry-pi-pcie-devices/issues/844"
buy_link: https://www.amazon.de/Adaptec-PCIe-einkanalig-Ultra320-SCSI-Karte-asc-29320lpe/dp/B009U73WU4
videos: []
---

U320 SCSI card (`9005:8017`) with a PCIe-to-PCI-X bridge on board. Tested on a Pi 5 through a
Waveshare PCIe TO PCIe x1 Board (C) (a standard x1 slot on the FFC connector), with a
tape drive (HP Ultrium 2, LTO-2) after one boot overlay (`dtoverlay=pcie-32bit-dma-pi5`)
and a patched `aic79xx` driver built from the Linux 6.18 sources; the stock Raspberry Pi
kernel does not build it, and the unpatched driver crashes the Pi. The link runs at PCIe
Gen 1, reads and writes are limited to 256 KiB per request, throughput is about 21-23 MB/s.
Details, patches and logs: https://gitlab.com/janfwesterkamp/pi5-aic79xx. Analysis and text generated with an AI model, which also ran the tests on real hardware
(handled by Jan F. Westerkamp).
