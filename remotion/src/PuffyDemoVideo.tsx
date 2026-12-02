import React from "react";
import {
  AbsoluteFill,
  Audio,
  OffthreadVideo,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { loadFont as loadInter } from "@remotion/google-fonts/Inter";
import { loadFont as loadMono } from "@remotion/google-fonts/JetBrainsMono";
import timingsData from "./audioTimings.json";

const { fontFamily: interFont } = loadInter();
const { fontFamily: monoFont } = loadMono();

export interface SegmentTiming {
  id: string;
  title: string;
  subtitle: string;
  audioFile: string;
  clip?: string | null;
  url?: string | null;
  audioDurationSec: number;
  startFrame: number;
  durationInFrames: number;
  audioDelayFrames: number;
}

const TitleCard: React.FC<{
  mode: "intro" | "outro";
  segment: SegmentTiming;
}> = ({ mode, segment }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();

  const enter = spring({
    frame,
    fps,
    config: { damping: 18, stiffness: 120 },
  });
  const fadeOut = interpolate(
    frame,
    [durationInFrames - 12, durationInFrames],
    [1, 0],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
  );

  const badges =
    mode === "intro"
      ? [
          "Local MCP Server (puffy.com Specs)",
          "8 Deterministic Guardrails",
          "Groq Critique & Compliant Rewrite",
          "Post-Rewrite Re-Verification",
        ]
      : [
          "Model-Agnostic LLM Client",
          "18/18 Eval Gate · 0 False Alarms",
          "Containerized FastAPI + React",
          "$0 AWS EC2 Deployment",
        ];

  return (
    <AbsoluteFill
      style={{
        background:
          "radial-gradient(circle at 20% 20%, #1e1b4b 0%, #0f172a 55%, #020617 100%)",
        fontFamily: interFont,
        color: "#f8fafc",
        justifyContent: "center",
        alignItems: "center",
        padding: 96,
        opacity: fadeOut,
      }}
    >
      <div
        style={{
          maxWidth: 1320,
          width: "100%",
          transform: `translateY(${interpolate(enter, [0, 1], [24, 0])}px)`,
          opacity: enter,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          textAlign: "center",
        }}
      >
        <div
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: 10,
            padding: "10px 22px",
            borderRadius: 999,
            border: "1px solid rgba(129, 140, 248, 0.35)",
            background: "rgba(79, 70, 229, 0.16)",
            color: "#c7d2fe",
            fontSize: 20,
            fontWeight: 600,
            letterSpacing: "0.02em",
            marginBottom: 28,
          }}
        >
          {mode === "intro"
            ? "INTERNAL CREATIVE QA & COMPLIANCE WORKFLOW"
            : "READY FOR PRODUCTION RULES"}
        </div>

        <h1
          style={{
            fontSize: mode === "intro" ? 86 : 64,
            fontWeight: 800,
            letterSpacing: "-0.03em",
            lineHeight: 1.08,
            margin: 0,
            color: "#ffffff",
          }}
        >
          {mode === "intro" ? "Puffy AdGuard" : segment.title}
        </h1>

        <p
          style={{
            fontSize: 30,
            lineHeight: 1.4,
            color: "#cbd5e1",
            marginTop: 22,
            marginBottom: 40,
            maxWidth: 1020,
          }}
        >
          {mode === "intro"
            ? "Deterministic Spec Guardrails, Local MCP Truth & Verified AI Rewrites"
            : "Swap public puffy.com rules with internal creative guidelines via a single JSON file."}
        </p>

        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            justifyContent: "center",
            gap: 14,
            marginBottom: 46,
          }}
        >
          {badges.map((b) => (
            <div
              key={b}
              style={{
                padding: "11px 20px",
                borderRadius: 10,
                background: "rgba(30, 41, 59, 0.85)",
                border: "1px solid rgba(148, 163, 184, 0.25)",
                fontSize: 20,
                fontWeight: 600,
                color: "#e2e8f0",
              }}
            >
              {b}
            </div>
          ))}
        </div>

        <div
          style={{
            padding: "16px 34px",
            borderRadius: 14,
            background: "rgba(16, 185, 129, 0.14)",
            border: "1.5px solid rgba(52, 211, 153, 0.55)",
            fontFamily: monoFont,
            fontSize: 30,
            fontWeight: 600,
            color: "#6ee7b7",
          }}
        >
          https://puffyai.duckdns.org
        </div>
      </div>
    </AbsoluteFill>
  );
};

const LiveClipScene: React.FC<{ segment: SegmentTiming }> = ({ segment }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();

  const opacity = interpolate(
    frame,
    [0, 8, durationInFrames - 8, durationInFrames],
    [0, 1, 1, 0],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
  );

  return (
    <AbsoluteFill
      style={{
        backgroundColor: "#0f172a",
        fontFamily: interFont,
        opacity,
      }}
    >
      {/* Crisp top executive callout strip (48px) leaving 95%+ scale for razor-sharp UI */}
      <div
        style={{
          height: 50,
          padding: "0 32px",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          backgroundColor: "#020617",
          borderBottom: "1px solid #1e293b",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
          <span
            style={{
              padding: "4px 12px",
              borderRadius: 999,
              background: "#4338ca",
              color: "#ffffff",
              fontSize: 15,
              fontWeight: 700,
            }}
          >
            LIVE APP
          </span>
          <span style={{ color: "#f8fafc", fontSize: 18, fontWeight: 600 }}>
            {segment.title}
          </span>
        </div>
        <div
          style={{
            fontFamily: monoFont,
            fontSize: 16,
            fontWeight: 600,
            color: "#6ee7b7",
          }}
        >
          https://puffyai.duckdns.org
        </div>
      </div>

      {/* Live 1920x1080 Browser Video at 95.3% scale (zero blur) */}
      <div
        style={{
          flex: 1,
          display: "flex",
          justifyContent: "center",
          alignItems: "center",
          padding: "10px 24px 14px",
        }}
      >
        <div
          style={{
            width: 1788,
            height: 1006,
            borderRadius: 10,
            overflow: "hidden",
            border: "1px solid #334155",
            boxShadow: "0 20px 50px rgba(0, 0, 0, 0.55)",
            backgroundColor: "#f8fafc",
          }}
        >
          {segment.clip && (
            <OffthreadVideo
              src={staticFile(segment.clip)}
              muted
              style={{
                width: "100%",
                height: "100%",
                objectFit: "cover",
              }}
            />
          )}
        </div>
      </div>
    </AbsoluteFill>
  );
};

export const PuffyDemoVideo: React.FC = () => {
  const segments = timingsData.segments as SegmentTiming[];

  return (
    <AbsoluteFill style={{ backgroundColor: "#020617" }}>
      {segments.map((seg) => (
        <Sequence
          key={seg.id}
          from={seg.startFrame}
          durationInFrames={seg.durationInFrames}
        >
          {seg.id === "intro" ? (
            <TitleCard mode="intro" segment={seg} />
          ) : seg.id === "outro" ? (
            <TitleCard mode="outro" segment={seg} />
          ) : (
            <LiveClipScene segment={seg} />
          )}

          <Sequence from={seg.audioDelayFrames}>
            <Audio src={staticFile(seg.audioFile)} />
          </Sequence>
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
