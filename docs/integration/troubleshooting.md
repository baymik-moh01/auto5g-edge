# Infrastructure Troubleshooting

## 1. CoreDNS external resolution failure

Symptoms:
- Internal Kubernetes DNS worked.
- External DNS returned SERVFAIL.
- Direct queries to public DNS servers worked.

Cause:
The upstream DNS resolver was unreachable from Pods.

Resolution:
- Create a dedicated K3s resolver configuration.
- Restart K3s and CoreDNS.
- Validate external DNS and HTTPS connectivity.

## 2. Flannel source NAT

Symptoms:
Independently initiated UDP traffic from a Pod reached
the RAN VM with a translated source IP and port.

Resolution:
- Configure a static route on the RAN VM.
- Add a targeted NAT exception on the Core VM.
- Preserve normal masquerading for other destinations.
- Persist the exception with a systemd service.

## 3. Kernel upgrade and missing gtp5g

Symptoms:
gtp5g was missing after reboot.

Cause:
The running kernel changed from 6.8.0-71-generic
to 6.8.0-151-generic.

Resolution:
- Verify matching kernel headers.
- Recompile gtp5g v0.9.16.
- Install and load the module.

## 4. RCU stalls during K3s shutdown

Symptoms:
- Kernel RCU stall warnings.
- K3s shutdown timeout.
- systemd-journald watchdog failure.

Investigation:
VirtualBox was confirmed to use the Windows hypervisor
NEM backend, which can introduce timing overhead.

A newer Linux kernel was activated after reboot.

Result:
A subsequent K3s shutdown and startup completed
successfully with gtp5g loaded.

The exact root cause remains unconfirmed.

## 5. Networking service lifecycle

Symptoms:
The custom networking service remained inactive after
stopping and starting K3s separately.

Resolution:
Change the systemd installation dependency to:

    WantedBy=k3s.service

The dependency and manual service activation were verified.

Automatic activation on a subsequent K3s start remains
to be tested.
