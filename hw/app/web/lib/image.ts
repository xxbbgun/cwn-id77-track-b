import sharp from "sharp";
import type { ImageStats } from "./rules";

/** S = short side · P = all pixels · W = pixels with R,G,B all >= 230 (from the real file, both modes). */
export async function analyzeImage(buf: Buffer): Promise<ImageStats & { width: number; height: number }> {
  try {
    const { data, info } = await sharp(buf).removeAlpha().toColourspace("srgb").raw().toBuffer({ resolveWithObject: true });
    const ch = info.channels;
    let W = 0;
    for (let i = 0; i < data.length; i += ch) {
      if (data[i] >= 230 && data[i + 1] >= 230 && data[i + 2] >= 230) W++;
    }
    return { width: info.width, height: info.height, S: Math.min(info.width, info.height), W, P: info.width * info.height };
  } catch {
    // undecodable image passes G2 (type+size) but cannot be judged → S=0 → R4 INVALID
    return { width: 0, height: 0, S: 0, W: 0, P: 0 };
  }
}

/** Image sent to the model: long side 384 px, bicubic, JPEG q95 (see results/train/prompt.md). */
export async function modelImageDataUrl(buf: Buffer): Promise<string> {
  try {
    const out = await sharp(buf).removeAlpha().resize({ width: 384, height: 384, fit: "inside", kernel: "cubic" }).jpeg({ quality: 95 }).toBuffer();
    return "data:image/jpeg;base64," + out.toString("base64");
  } catch {
    return "data:image/jpeg;base64," + buf.toString("base64");
  }
}
