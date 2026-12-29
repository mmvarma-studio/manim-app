import { describe, expect, it } from "vitest";

import {
  DEFAULT_EXPORT_PROFILE,
  SceneDslV2Schema,
  planPromptToSceneIR,
  totalDslDurationSec,
  upgradeV1ToV2,
} from "../src/index";

describe("Scene DSL v2.0", () => {
  it("exposes 1920x1080 30fps MP4/H.264 default export profile", () => {
    expect(DEFAULT_EXPORT_PROFILE.width).toBe(1920);
    expect(DEFAULT_EXPORT_PROFILE.height).toBe(1080);
    expect(DEFAULT_EXPORT_PROFILE.fps).toBe(30);
    expect(DEFAULT_EXPORT_PROFILE.format).toBe("mp4");
    expect(DEFAULT_EXPORT_PROFILE.codec).toBe("h264");
  });

  it("losslessly upgrades legacy SceneIR v1.0 to valid Scene DSL v2.0", () => {
    const v1 = planPromptToSceneIR("Create a blue circle and move it to the right.", {
      preset: "720p30",
    });
    expect(v1.ok).toBe(true);
    if (!v1.ok) return;

    const v2 = upgradeV1ToV2(v1.sceneIR);
    expect(v2.dslVersion).toBe("2.0");
    expect(v2.policy).toBe("strict_no_ai");
    expect(v2.exportProfile.width).toBe(1280);
    expect(v2.exportProfile.height).toBe(720);
    expect(v2.scenes.length).toBeGreaterThanOrEqual(1);
    expect(totalDslDurationSec(v2)).toBeGreaterThan(0);

    const reparsed = SceneDslV2Schema.safeParse(v2);
    expect(reparsed.success).toBe(true);
  });
});
