---
layout: card
title: 'ASUS U3S6 2xSATA / 2xUSB 3.0'
picture: "/images/storage-asus-u3s6.jpg"
functionality_cm4: 'Full'
functionality_pi5: 'Currently Testing'
driver_required: 'No'
github_issue: 'https://github.com/geerlingguy/raspberry-pi-pcie-devices/issues/468'
buy_link: https://amzn.to/3vBcfss
videos: []
---

The ASUS U3S6 is a PCIe x4 USB 3.0 and SATA 3 card with a PLX bridge (PEX 8608), using a Marvell 912x SATA controller and a NEC USB 3.0 controller. It works fine with both SATA and USB 3.0: USB was tested with a USB 3.0 WD HDD and an Xilinx platform cable (both detected and working), and SATA with an Intel SSD. Both drives mounted correctly and were fully accessible on the CM4.
