import React from "react";
import { Composition } from "remotion";
import { PuffyDemoVideo } from "./PuffyDemoVideo";
import timingsData from "./audioTimings.json";

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="PuffyAdGuardDemo"
      component={PuffyDemoVideo}
      durationInFrames={timingsData.totalDurationFrames}
      fps={timingsData.fps}
      width={timingsData.width}
      height={timingsData.height}
    />
  );
};
