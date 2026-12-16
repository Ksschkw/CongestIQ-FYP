#ifndef MARL_MULTI_ENV_H
#define MARL_MULTI_ENV_H

#include "ns3/opengym-module.h"
#include "ns3/tcp-socket-base.h"
#include "ns3/packet-sink.h"
#include "ns3/queue.h"
#include "ns3/ipv4-address.h"
#include "ns3/address.h"
#include <vector>

namespace ns3 {

class MyMultiGymEnv : public OpenGymEnv
{
public:
  static TypeId GetTypeId (void);
  MyMultiGymEnv ();
  MyMultiGymEnv (uint32_t nAgents, Time stepTime);
  virtual ~MyMultiGymEnv () override;

  void SetSockets (std::vector<Ptr<TcpSocketBase>> sockets);
  void SetSinks (std::vector<Ptr<PacketSink>> sinks);
  void SetSimDuration (double duration);
  void SetLegacyIndex (int32_t legacyIndex);
  void SetSenderAddresses (const std::vector<Ipv4Address>& addresses);
  void SetReceiverAddresses (const std::vector<Ipv4Address>& addresses);
  void SetBottleneckQueue (Ptr<Queue<Packet>> queue);
  void NotifyBottleneckDrop (Ptr<const Packet> packet);
  void NotifySinkRx (Ptr<const Packet> packet, const Address& from, const Address& to);
  void Start ();   // call this after OpenGymInterface and sockets are set

  void UpdateMetrics ();

  virtual Ptr<OpenGymSpace> GetActionSpace () override;
  virtual Ptr<OpenGymSpace> GetObservationSpace () override;
  virtual Ptr<OpenGymDataContainer> GetObservation () override;
  virtual float GetReward () override;
  virtual bool ExecuteActions (Ptr<OpenGymDataContainer> action) override;
  virtual bool GetGameOver () override;
  virtual std::string GetExtraInfo () override;

private:
  void ScheduleNextStateRead ();
  uint32_t m_nAgents;
  Time m_stepTime;
  std::vector<Ptr<TcpSocketBase>> m_sockets;
  std::vector<Ptr<PacketSink>> m_sinks;
  std::vector<uint64_t> m_lastRxBytes;
  std::vector<float> m_throughputBps;
  std::vector<float> m_sRttMs;
  std::vector<float> m_lossRates;
  std::vector<float> m_cwnd;
  std::vector<float> m_minRtt;
  double m_simDuration;
  int32_t m_legacyIndex {-1};
  std::vector<Ipv4Address> m_senderAddresses;
  std::vector<Ipv4Address> m_receiverAddresses;
  std::vector<uint32_t> m_stepDrops;
  std::vector<uint32_t> m_stepRxPackets;
  bool m_started {false};
  bool m_gameOver {false};
};

} // namespace ns3

#endif