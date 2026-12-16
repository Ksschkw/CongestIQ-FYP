# Topology correction: default FqCoDel queue disc and the DropTail queue

Date: 16 December 2026

## What was found

The report and earlier notes describe the bottleneck as a DropTail queue of
100 packets, configured through PointToPointHelper::SetQueue. During the paper
work a runtime check showed that every device in the ns-3 topology also had a
root queue disc of type ns3::FqCoDelQueueDisc with MaxSize 10240 packets.
ipv4-address-helper.cc installs a default traffic-control configuration
(TrafficControlHelper::Default, which uses FqCoDelQueueDisc) on any device that
aggregates a NetDeviceQueueInterface, when the node has a TrafficControlLayer.
InternetStackHelper always aggregates the TrafficControlLayer, and
PointToPointHelper aggregates the interface by default because flow control is
enabled.

Consequences:

1. The bottleneck buffer in the previous evaluation runs was the FqCoDel queue
   disc, not the configured device DropTail queue. The device TxQueue (100p)
   stayed almost empty and the queue-disc drop trace produced the loss records
   in FlowMonitor (reasonCode 4, DROP_QUEUE_DISC).
2. A 60 second two-flow TCP CUBIC run with the default configuration reproduced
   the report value exactly: 9936.9 kbps, 60.88 ms, 0.047 percent loss,
   Jain 0.9992. This confirms the previous report numbers came from the
   default queue-disc configuration.
3. With the default queue disc the queue-size sweep could not control the
   bottleneck buffer, and the per-step loss observation did not see drops
   because it listened to the device queue trace.

## The fix

Both simulators now call DisableFlowControl() on the access and bottleneck
link helpers before the links are installed. This stops PointToPointHelper
from aggregating NetDeviceQueueInterface, so IPv4AddressHelper does not
install a default queue disc. The device DropTail queue is then the only queue
on the link, and its size is controlled by the queueSize argument.

## Effect on results

With the genuine DropTail 100-packet queue the CUBIC baseline is 9757.5 kbps,
51.80 ms, 0.467 percent loss and Jain 0.9990, compared with the earlier
FqCoDel value of 9936.9 kbps, 60.88 ms, 0.047 percent and 0.9992. The learned
policy result is unchanged (8696.3 kbps, 22.80 ms, 0.000 percent, 1.0000)
because its window stays below the BDP and the queue does not build. The
paper uses the drop-tail evaluation set stored in docu/paper/results.
