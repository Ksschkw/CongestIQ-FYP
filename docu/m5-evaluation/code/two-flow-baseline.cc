/* -*- Mode:C++; c-file-style:"gnu"; indent-tabs-mode:nil; -*- */
/*
 * two-flow-baseline.cc
 * M5: N flows of the same TCP variant sharing a bottleneck.
 *
 * The original program ran exactly two flows on fixed link parameters. The
 * paper experiments need the same topology for N flows and for parameter
 * sweeps, so the topology arguments and the flow count are now command-line
 * options. The defaults reproduce the original two-flow evaluation.
 */

#include "ns3/core-module.h"
#include "ns3/network-module.h"
#include "ns3/internet-module.h"
#include "ns3/point-to-point-module.h"
#include "ns3/applications-module.h"
#include "ns3/flow-monitor-module.h"
#include "ns3/ipv4-global-routing-helper.h"
#include "ns3/traffic-control-module.h"
#include "ns3/tcp-socket-base.h"
#include <vector>

using namespace ns3;

NS_LOG_COMPONENT_DEFINE ("TwoFlowBaseline");

int main (int argc, char *argv[])
{
  std::string tcpVariant = "TcpCubic";
  double duration = 60.0;
  uint32_t nFlows = 2;
  uint32_t run = 1;
  double jitter = 0.0;
  std::string bottleneckRate = "10Mbps";
  std::string bottleneckDelay = "20ms";
  std::string queueSize = "100p";
  std::string accessRate = "100Mbps";
  std::string accessDelay = "1ms";
  std::string flowmonFile = "";

  CommandLine cmd;
  cmd.AddValue ("tcp", "TCP variant (TcpNewReno, TcpCubic, TcpBbr)", tcpVariant);
  cmd.AddValue ("duration", "Simulation duration (seconds)", duration);
  cmd.AddValue ("nFlows", "Number of competing flows", nFlows);
  cmd.AddValue ("simSeed", "Seed run number", run);
  cmd.AddValue ("jitter", "Maximum random start offset per flow in seconds", jitter);
  cmd.AddValue ("bottleneckRate", "Bottleneck link data rate", bottleneckRate);
  cmd.AddValue ("bottleneckDelay", "Bottleneck one-way propagation delay", bottleneckDelay);
  cmd.AddValue ("queueSize", "Bottleneck DropTail queue size", queueSize);
  cmd.AddValue ("accessRate", "Access link data rate", accessRate);
  cmd.AddValue ("accessDelay", "Access link one-way delay", accessDelay);
  cmd.AddValue ("flowmonFile", "FlowMonitor XML output path", flowmonFile);
  cmd.Parse (argc, argv);

  SeedManager::SetSeed (1);
  SeedManager::SetRun (run);

  // Create nodes
  NodeContainer senders, receivers, routers;
  senders.Create (nFlows);
  receivers.Create (nFlows);
  routers.Create (2);

  // Links
  PointToPointHelper accessLink;
  accessLink.SetDeviceAttribute ("DataRate", StringValue (accessRate));
  accessLink.SetChannelAttribute ("Delay", StringValue (accessDelay));

  PointToPointHelper bottleneckLink;
  bottleneckLink.SetDeviceAttribute ("DataRate", StringValue (bottleneckRate));
  bottleneckLink.SetChannelAttribute ("Delay", StringValue (bottleneckDelay));
  bottleneckLink.SetQueue ("ns3::DropTailQueue", "MaxSize", StringValue (queueSize));

  // Prevent IPv4AddressHelper from installing its default FqCoDel queue disc
  // so that the configured device DropTail queue is the bottleneck buffer.
  accessLink.DisableFlowControl ();
  bottleneckLink.DisableFlowControl ();

  std::vector<NetDeviceContainer> senderDevs (nFlows);
  for (uint32_t i = 0; i < nFlows; ++i)
    senderDevs[i] = accessLink.Install (senders.Get (i), routers.Get (0));

  NetDeviceContainer bottleDev = bottleneckLink.Install (routers.Get (0), routers.Get (1));

  std::vector<NetDeviceContainer> recvDevs (nFlows);
  for (uint32_t i = 0; i < nFlows; ++i)
    recvDevs[i] = accessLink.Install (routers.Get (1), receivers.Get (i));

  InternetStackHelper stack;
  stack.Install (senders);
  stack.Install (receivers);
  stack.Install (routers);

  // Resolve the TCP variant TypeId.
  TypeId tcpTid;
  NS_ABORT_MSG_UNLESS (TypeId::LookupByNameFailSafe ("ns3::" + tcpVariant, &tcpTid),
                       "TypeId ns3::" << tcpVariant << " not found");

  // Set the congestion control algorithm on each sender's TCP sockets. The
  // call must run after InternetStackHelper::Install and SetFailSafe rejects a
  // path that matches no object.
  for (uint32_t i = 0; i < senders.GetN (); ++i)
    {
      std::string path = "/NodeList/" + std::to_string (senders.Get (i)->GetId ()) +
                         "/$ns3::TcpL4Protocol/SocketType";
      bool ok = Config::SetFailSafe (path, TypeIdValue (tcpTid));
      NS_ABORT_MSG_UNLESS (ok, "Could not set SocketType at " << path);
    }

  Ipv4AddressHelper addr;
  std::vector<Ipv4InterfaceContainer> recvIfs (nFlows);
  for (uint32_t i = 0; i < nFlows; ++i)
    {
      std::ostringstream subnet;
      subnet << "10.1." << (i + 1) << ".0";
      addr.SetBase (subnet.str ().c_str (), "255.255.255.0");
      addr.Assign (senderDevs[i]);

      std::ostringstream subnet2;
      subnet2 << "10.2." << (i + 1) << ".0";
      addr.SetBase (subnet2.str ().c_str (), "255.255.255.0");
      recvIfs[i] = addr.Assign (recvDevs[i]);
    }
  addr.SetBase ("10.3.0.0", "255.255.255.0");
  addr.Assign (bottleDev);

  Ipv4GlobalRoutingHelper::PopulateRoutingTables ();

  uint16_t portBase = 50000;

  // Sinks
  for (uint32_t i = 0; i < nFlows; ++i)
    {
      PacketSinkHelper sinkHelper ("ns3::TcpSocketFactory",
                                   InetSocketAddress (Ipv4Address::GetAny (), portBase + i));
      ApplicationContainer sinkApp = sinkHelper.Install (receivers.Get (i));
      sinkApp.Start (Seconds (0.0));
      sinkApp.Stop (Seconds (duration));
    }

  // Sources
  Ptr<UniformRandomVariable> startJitter = CreateObject<UniformRandomVariable> ();
  for (uint32_t i = 0; i < nFlows; ++i)
    {
      BulkSendHelper source ("ns3::TcpSocketFactory",
                             InetSocketAddress (recvIfs[i].GetAddress (1), portBase + i));
      source.SetAttribute ("MaxBytes", UintegerValue (0));
      ApplicationContainer app = source.Install (senders.Get (i));
      double startTime = (jitter > 0.0) ? startJitter->GetValue (0.0, jitter) : 0.0;
      app.Start (Seconds (startTime));
      app.Stop (Seconds (duration));
    }

  // FlowMonitor
  FlowMonitorHelper flowmonHelper;
  Ptr<FlowMonitor> flowmon = flowmonHelper.InstallAll ();

  Simulator::Stop (Seconds (duration));
  Simulator::Run ();

  if (flowmonFile.empty ())
    {
      flowmonFile = "two-flow-" + tcpVariant + ".flowmon";
    }
  flowmon->SerializeToXmlFile (flowmonFile, false, true);
  NS_LOG_INFO ("FlowMonitor XML written to " << flowmonFile);

  Simulator::Destroy ();
  return 0;
}
