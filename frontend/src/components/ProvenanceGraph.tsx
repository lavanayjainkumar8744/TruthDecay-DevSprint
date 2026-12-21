"use client";

import { useMemo, useState } from "react";
import dagre from "@dagrejs/dagre";
import {
  Background,
  Controls,
  Handle,
  MarkerType,
  Position,
  ReactFlow,
  type Edge,
  type Node,
  type NodeProps,
} from "@xyflow/react";
import type { GraphEdge, GraphNode, NodeType } from "@/lib/types";

interface ProvenanceGraphProps {
  claimText: string;
  nodes: GraphNode[];
  edges: GraphEdge[];
  selectedNodeId: string | null;
  selectedEdgeId: string | null;
  onSelectNode: (node: GraphNode) => void;
  onSelectEdge: (edge: GraphEdge) => void;
}

const NODE_META: Record<NodeType, { border: string; tag: string; tagColor: string }> = {
  PRIMARY_ANCHOR: {
    border: "border-[#147D75]",
    tag: "Primary source candidate",
    tagColor: "text-[#147D75]",
  },
  GROUND_TRUTH_EXECUTION: {
    border: "border-[#236A9B]",
    tag: "Command check",
    tagColor: "text-[#236A9B]",
  },
  AI_ECHO_CLUSTER: {
    border: "border-[#A43D3D]",
    tag: "Repeated cluster",
    tagColor: "text-[#A43D3D]",
  },
  SECONDARY_DOC: {
    border: "border-[#B96B24]",
    tag: "Secondary source",
    tagColor: "text-[#B96B24]",
  },
  UNVERIFIED: {
    border: "border-[#D7E1E8]",
    tag: "Unverified source",
    tagColor: "text-[#52606D]",
  },
};

type CustomNodeData = {
  title: string;
  subtitle: string;
  borderClass: string;
  subtitleClass: string;
  selected: boolean;
  isClaim?: boolean;
};

function CaseNode({ data }: NodeProps<Node<CustomNodeData>>) {
  return (
    <div
      className={`w-[240px] rounded border bg-white px-3 py-2.5 text-left cursor-pointer ${
        data.borderClass
      } ${data.selected ? "ring-2 ring-[#236A9B]" : ""}`}
    >
      {!data.isClaim && (
        <Handle type="target" position={Position.Top} className="!bg-[#17324D] !w-2 !h-2" />
      )}
      <p className={`text-[11px] font-medium ${data.subtitleClass}`}>{data.subtitle}</p>
      <p className="text-xs font-semibold text-[#17324D] mt-0.5 leading-snug break-words">
        {data.title}
      </p>
      <Handle type="source" position={Position.Bottom} className="!bg-[#17324D] !w-2 !h-2" />
    </div>
  );
}

const nodeTypes = { caseNode: CaseNode };

function layoutGraph(
  claimText: string,
  rawNodes: GraphNode[],
  rawEdges: GraphEdge[],
  selectedNodeId: string | null,
  selectedEdgeId: string | null
) {
  const g = new dagre.graphlib.Graph();
  g.setDefaultEdgeLabel(() => ({}));
  g.setGraph({ rankdir: "TB", nodesep: 40, ranksep: 64 });

  const nodeW = 240;
  const nodeH = 76;

  // Claim node at top
  g.setNode("claim_root", { width: nodeW, height: nodeH });

  for (const n of rawNodes) {
    g.setNode(n.id, { width: nodeW, height: nodeH });
  }

  // Connect claim_root to top-level sources
  const targets = new Set(rawEdges.map((e) => e.target));
  for (const n of rawNodes) {
    if (!targets.has(n.id) || n.node_type === "PRIMARY_ANCHOR") {
      g.setEdge("claim_root", n.id);
    }
  }
  for (const e of rawEdges) {
    g.setEdge(e.source, e.target);
  }

  dagre.layout(g);

  const flowNodes: Node<CustomNodeData>[] = [
    {
      id: "claim_root",
      type: "caseNode",
      position: {
        x: (g.node("claim_root")?.x ?? 0) - nodeW / 2,
        y: (g.node("claim_root")?.y ?? 0) - nodeH / 2,
      },
      data: {
        title: claimText.length > 90 ? `${claimText.slice(0, 90)}…` : claimText,
        subtitle: "Claim under review",
        borderClass: "border-[#17324D] border-2",
        subtitleClass: "text-[#17324D]",
        selected: false,
        isClaim: true,
      },
    },
    ...rawNodes.map((n) => {
      const pos = g.node(n.id);
      const meta = NODE_META[n.node_type];
      return {
        id: n.id,
        type: "caseNode",
        position: { x: (pos?.x ?? 0) - nodeW / 2, y: (pos?.y ?? 0) - nodeH / 2 },
        data: {
          title: n.label,
          subtitle: meta.tag,
          borderClass: meta.border,
          subtitleClass: meta.tagColor,
          selected: n.id === selectedNodeId,
        },
      };
    }),
  ];

  let cycleStep = 0;
  const flowEdges: Edge[] = [
    ...rawNodes
      .filter((n) => !targets.has(n.id) || n.node_type === "PRIMARY_ANCHOR")
      .map((n) => ({
        id: `root_${n.id}`,
        source: "claim_root",
        target: n.id,
        style: { stroke: "#D7E1E8", strokeWidth: 1.2 },
        markerEnd: { type: MarkerType.ArrowClosed, color: "#9AA5B1" },
      })),
    ...rawEdges.map((e) => {
      if (e.is_cycle_edge) cycleStep += 1;
      const isSelected = e.id === selectedEdgeId;
      const stroke = e.is_cycle_edge
        ? "#A43D3D"
        : e.relation === "VERIFIES"
        ? "#147D75"
        : e.relation === "CONTRADICTS"
        ? "#A43D3D"
        : e.is_inferred
        ? "#B96B24"
        : "#17324D";

      const label = e.is_cycle_edge
        ? `Loop step ${cycleStep}: cites`
        : e.is_inferred
        ? `Similar (${Math.round(e.similarity * 100)}%)`
        : e.relation === "CITES"
        ? "Cites"
        : e.relation === "VERIFIES"
        ? "Confirms"
        : "Conflicts";

      return {
        id: e.id,
        source: e.source,
        target: e.target,
        label,
        style: {
          stroke,
          strokeWidth: isSelected ? 2.6 : e.is_cycle_edge ? 2 : 1.5,
          strokeDasharray: e.is_inferred ? "6 4" : undefined,
        },
        labelStyle: { fill: "#1F2933", fontSize: 11, fontWeight: 500 },
        labelBgStyle: { fill: "#FFFFFF", fillOpacity: 0.95 },
        markerEnd: { type: MarkerType.ArrowClosed, color: stroke },
      };
    }),
  ];

  return { flowNodes, flowEdges };
}

export function ProvenanceGraph({
  claimText,
  nodes,
  edges,
  selectedNodeId,
  selectedEdgeId,
  onSelectNode,
  onSelectEdge,
}: ProvenanceGraphProps) {
  const [viewMode, setViewMode] = useState<"graph" | "table">("graph");
  const [resetKey, setResetKey] = useState(0);

  const { flowNodes, flowEdges } = useMemo(
    () => layoutGraph(claimText, nodes, edges, selectedNodeId, selectedEdgeId),
    [claimText, nodes, edges, selectedNodeId, selectedEdgeId]
  );

  const labelById = useMemo(() => {
    const map: Record<string, string> = {};
    for (const n of nodes) map[n.id] = n.label;
    return map;
  }, [nodes]);

  return (
    <section className="bg-white border border-[#D7E1E8] rounded-lg p-4 flex flex-col gap-3 min-h-[520px]">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-base font-semibold text-[#17324D]">Source relationships</h2>

        <div className="flex items-center gap-2">
          {viewMode === "graph" && (
            <button
              type="button"
              onClick={() => setResetKey((k) => k + 1)}
              className="rounded border border-[#D7E1E8] bg-white hover:bg-[#F3F7FA] px-2.5 py-1 text-xs font-medium text-[#17324D] cursor-pointer"
            >
              Reset view
            </button>
          )}
          <div className="flex rounded border border-[#D7E1E8] overflow-hidden text-xs">
            <button
              type="button"
              onClick={() => setViewMode("graph")}
              className={`px-2.5 py-1 font-medium cursor-pointer ${
                viewMode === "graph"
                  ? "bg-[#236A9B] text-white"
                  : "bg-white text-[#1F2933] hover:bg-[#F3F7FA]"
              }`}
            >
              Graph
            </button>
            <button
              type="button"
              onClick={() => setViewMode("table")}
              className={`px-2.5 py-1 font-medium cursor-pointer ${
                viewMode === "table"
                  ? "bg-[#236A9B] text-white"
                  : "bg-white text-[#1F2933] hover:bg-[#F3F7FA]"
              }`}
            >
              Table
            </button>
          </div>
        </div>
      </div>

      {/* Legend */}
      <div className="flex flex-wrap items-center gap-x-5 gap-y-1.5 text-xs text-[#1F2933] border-b border-[#D7E1E8] pb-2.5">
        <span className="flex items-center gap-1.5">
          <span className="inline-block w-5 border-t-2 border-[#17324D]" />
          Observed citation
        </span>
        <span className="flex items-center gap-1.5">
          <span className="inline-block w-5 border-t-2 border-dashed border-[#B96B24]" />
          Similar wording only
        </span>
        <span className="flex items-center gap-1.5">
          <span className="inline-block w-5 border-t-2 border-[#A43D3D]" />
          Citation loop
        </span>
        <span className="flex items-center gap-1.5">
          <span className="inline-block w-3 h-3 rounded-sm border-2 border-[#147D75]" />
          Primary source candidate
        </span>
      </div>

      {viewMode === "graph" ? (
        <div className="flex-1 min-h-[420px] rounded border border-[#D7E1E8] bg-[#F3F7FA]">
          <ReactFlow
            key={resetKey}
            nodes={flowNodes}
            edges={flowEdges}
            nodeTypes={nodeTypes}
            fitView
            fitViewOptions={{ padding: 0.2 }}
            onNodeClick={(_, node) => {
              const found = nodes.find((n) => n.id === node.id);
              if (found) onSelectNode(found);
            }}
            onEdgeClick={(_, edge) => {
              const found = edges.find((e) => e.id === edge.id);
              if (found) onSelectEdge(found);
            }}
          >
            <Background color="#D7E1E8" gap={20} />
            <Controls />
          </ReactFlow>
        </div>
      ) : (
        <div className="overflow-x-auto border border-[#D7E1E8] rounded">
          <table className="w-full text-left text-xs border-collapse">
            <thead className="bg-[#F3F7FA] text-[#17324D] border-b border-[#D7E1E8]">
              <tr>
                <th className="py-2 px-3 font-medium">From</th>
                <th className="py-2 px-3 font-medium">Relationship</th>
                <th className="py-2 px-3 font-medium">To</th>
                <th className="py-2 px-3 font-medium">Basis</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#D7E1E8]">
              {edges.map((e) => (
                <tr
                  key={e.id}
                  onClick={() => onSelectEdge(e)}
                  className="hover:bg-[#F3F7FA] cursor-pointer"
                >
                  <td className="py-2 px-3 text-[#1F2933]">{labelById[e.source] ?? e.source}</td>
                  <td className="py-2 px-3 font-medium text-[#17324D]">
                    {e.is_cycle_edge
                      ? "Citation loop"
                      : e.is_inferred
                      ? `Similar (${Math.round(e.similarity * 100)}%)`
                      : e.relation}
                  </td>
                  <td className="py-2 px-3 text-[#1F2933]">{labelById[e.target] ?? e.target}</td>
                  <td className="py-2 px-3 text-[#52606D]">
                    {e.is_inferred ? "Similar wording; copying not proven" : "Link found on page"}
                  </td>
                </tr>
              ))}
              {edges.length === 0 && (
                <tr>
                  <td colSpan={4} className="py-4 px-3 text-center text-[#52606D]">
                    No citation links or passage similarities were found between these sources.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
