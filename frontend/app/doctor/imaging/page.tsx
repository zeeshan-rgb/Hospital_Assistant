"use client";
import { useEffect, useRef, useState } from "react";
import { ErrorNote, Page } from "@/components/ui";
import { Image, parse, sample } from "@/lib/dicom";

export default function Imaging() {
  const [image, setImage] = useState<Image>();
  const [level, setLevel] = useState({ centre: 0, width: 1 });
  const [error, setError] = useState("");
  const canvas = useRef<HTMLCanvasElement>(null);

  function open(buffer: ArrayBuffer) {
    try {
      const next = parse(buffer);
      setImage(next); setLevel({ centre: next.centre, width: next.width }); setError("");
    } catch (e) { setImage(undefined); setError((e as Error).message); }
  }

  useEffect(() => {
    const ctx = canvas.current?.getContext("2d");
    if (!ctx || !image) return;
    const picture = ctx.createImageData(image.columns, image.rows);
    const low = level.centre - level.width / 2;
    image.pixels.forEach((value, i) => {
      let grey = Math.max(0, Math.min(255, ((value - low) / level.width) * 255));
      if (image.inverted) grey = 255 - grey;
      picture.data.set([grey, grey, grey, 255], i * 4);
    });
    ctx.putImageData(picture, 0, 0);
  }, [image, level]);

  return (
    <Page title="Image viewer" hint="Opens an uncompressed DICOM image on this computer. The file is not uploaded. For teaching only, not for diagnosis.">
      <div className="card flex flex-wrap items-center gap-3">
        <label className="text-sm">Open a file <input type="file" accept=".dcm,application/dicom" className="ml-2" onChange={async (e) => { const file = e.target.files?.[0]; if (file) open(await file.arrayBuffer()); }} /></label>
        <button className="btn-light" onClick={() => open(sample())}>Show the drawn sample</button>
      </div>
      <ErrorNote message={error} />
      {image && (
        <section className="card space-y-3" aria-label="Image">
          <canvas ref={canvas} width={image.columns} height={image.rows} role="img" aria-label="DICOM image" className="mx-auto max-w-full rounded-lg bg-black" />
          {(["centre", "width"] as const).map((key) => (
            <label key={key} className="flex items-center gap-3 text-sm"><span className="w-28">{key === "centre" ? "Brightness level" : "Contrast width"}</span>
              <input type="range" className="flex-1" min={key === "centre" ? image.centre - image.width : 1} max={key === "centre" ? image.centre + image.width : image.width * 2} value={level[key]} onChange={(e) => setLevel({ ...level, [key]: Number(e.target.value) })} />
            </label>
          ))}
          <dl className="grid grid-cols-[auto_1fr] gap-x-4 text-sm">{image.tags.map(([name, value]) => <div key={name} className="contents"><dt className="muted">{name}</dt><dd>{value}</dd></div>)}</dl>
        </section>
      )}
    </Page>
  );
}
