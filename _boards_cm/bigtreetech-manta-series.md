---
layout: board
title: 'BigTreeTech Manta Series'
short_description: "BigTreeTech's line of CM4-based 3D printer control boards."
status: 'production'
picture: "/images/board-bigtreetech-manta-series.jpg"
github_issue: 'https://github.com/geerlingguy/raspberry-pi-pcie-devices/issues/551'
link: 'https://biqu.equipment/collections/control-board/products/manta-m4p-m8p'
videos: []
---

BigTreeTech makes and sells a line of 3D printer boards that use the CM4: the Manta M4P, M5P, M8P, and E3EZ. They run an all-in-one Klipper setup via a CM4 (or their own CB1 board), exposing USB, Ethernet, GPIO, CSI, DSI, and a MicroSD slot for the CM4, while the rest of the board runs on its own STM32 chip. They can theoretically run without a CM4 as standalone boards on Marlin or Klipper, though that is not an officially supported mode.
