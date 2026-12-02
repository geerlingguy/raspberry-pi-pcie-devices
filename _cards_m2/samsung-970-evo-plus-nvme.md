---
layout: card
title: "Samsung 970 EVO Plus 250 GB NVMe SSD"
picture: "/images/m2-samsung-970-evo-plus-nvme.jpg"
functionality_cm4: "Full"
functionality_pi5: "Full"
driver_required: "No"
github_issue: "https://github.com/geerlingguy/raspberry-pi-pcie-devices/issues/48"
buy_link: https://amzn.to/2MfPhTP
videos:
  - https://www.youtube.com/watch?v=HUamq0ey8_M
---
I put this drive through its paces using an M.2 to PCI Express adapter card. It runs fast—double the random IO performance when connected to the same Pi via a USB 3.0 adapter!

I am still doing some more testing on this drive to see how well I can get it to work with the Compute Module 4 as a viable boot volume or general fast storage device.

## Raspberry Pi 5

The Samsung PM981a (the OEM version of the 970 EVO Plus) works on the Pi 5 without any extra drivers. [@rretanubun](https://github.com/rretanubun) tested a 512 GB PM981a in an [Argon NEO 5 M.2 NVMe case](https://argon40.com/products/argon-neo-5-m-2-nvme-for-raspberry-pi-5) on an 8 GB Pi 5, with the following results:

| Benchmark                  | Result      |
| -------------------------- | ----------- |
| iozone 4K random read      | 73.74 MB/s  |
| iozone 4K random write     | 167.21 MB/s |
| iozone 1M random read      | 412.16 MB/s |
| iozone 1M random write     | 381.59 MB/s |
| iozone 1M sequential read  | 419.09 MB/s |
| iozone 1M sequential write | 377.52 MB/s |
