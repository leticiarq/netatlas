import { EncapsulationDiagram } from "./EncapsulationDiagram.jsx";
import { HeaderDiagram } from "./HeaderDiagram.jsx";
import { LayersDiagram } from "./LayersDiagram.jsx";
import { SequenceDiagram } from "./SequenceDiagram.jsx";
import { TopologyDiagram } from "./TopologyDiagram.jsx";

/** Renders a `::: diagram <kind> [id]` directive. */
export function Diagram({ args: [kind, id] }) {
  if (kind === "header") return <HeaderDiagram id={id} />;
  if (kind === "sequence") return <SequenceDiagram id={id} />;
  if (kind === "layers") return <LayersDiagram />;
  if (kind === "topology") return <TopologyDiagram />;
  if (kind === "encapsulation") return <EncapsulationDiagram />;
  return null;
}
