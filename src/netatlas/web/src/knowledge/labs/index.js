import { EncapsulationLab, OsiLab } from "./architecture.jsx";
import { ArpLab, NatLab, SubnetLab } from "./addressing.jsx";
import { DhcpLab, DnsLab, HttpLab, TlsLab } from "./application.jsx";
import { FirewallLab, RoutingLab, TtlLab, VlanLab } from "./network.jsx";
import { PerformanceLab, PhysicalLab } from "./physical.jsx";
import { HandshakeLab, TcpUdpLab } from "./transport.jsx";

/** Lab id (content/labs.js) → interactive component. */
export const labComponents = {
  osi: OsiLab,
  encapsulation: EncapsulationLab,
  subnetting: SubnetLab,
  arp: ArpLab,
  dhcp: DhcpLab,
  "tcp-handshake": HandshakeLab,
  "tcp-udp": TcpUdpLab,
  dns: DnsLab,
  ttl: TtlLab,
  routing: RoutingLab,
  http: HttpLab,
  tls: TlsLab,
  performance: PerformanceLab,
  nat: NatLab,
  vlan: VlanLab,
  firewall: FirewallLab,
  physical: PhysicalLab,
};
