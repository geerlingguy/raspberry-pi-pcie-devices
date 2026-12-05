---
layout: card
title: 'Creative Labs SB0880 X-Fi Titanium 7.1'
picture: "/images/multimedia-creative-sb0880-x-fi-titanium.jpg"
functionality_cm4: 'Currently Testing'
functionality_pi5: 'Untested'
driver_required: 'Yes'
github_issue: 'https://github.com/geerlingguy/raspberry-pi-pcie-devices/issues/538'
buy_link: https://amzn.to/42jzVza
videos: []
---

The Creative Labs SB0880 (Sound Blaster X-Fi Titanium 7.1) can still be bought new on Amazon. To get it running it may be necessary to set dtoverlay=pcie-32bit-dma in /boot/config.txt and possibly recompile the kernel with CONFIG_SND_HDA_INTEL (may not be required on stock 64-bit Pi OS — needs testing). Related: SB1040 on CM4.
