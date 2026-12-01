# GTP5G Kernel Module

## Purpose

The gtp5g kernel module supports GTP-U packet processing
required by the free5GC User Plane Function.

SCTP is required for communication between the gNB and AMF.

## Selected version

- gtp5g: v0.9.16
- Target free5GC release: v4.2.2
- Validated Linux kernel: 6.8.0-151-generic

## Installation

Run on the Core VM:

    bash install.sh

## Verification

    uname -r
    modinfo gtp5g
    lsmod | grep -E 'gtp5g|sctp'

The module vermagic must match the running Linux kernel.

## Kernel upgrades

An external kernel module is compiled for a specific
kernel release.

After upgrading from 6.8.0-71-generic to
6.8.0-151-generic, gtp5g was no longer available.

Recompiling and reinstalling the module resolved the issue.

If the kernel changes again, rebuild gtp5g for the new kernel.

DKMS integration is a possible future improvement.

## Module loading

The upstream installation creates:

    /etc/modules-load.d/gtp5g.conf

The Auto5G configuration separately loads SCTP.

Unsigned external module warnings were observed, but
module compilation, loading and initialization succeeded.
