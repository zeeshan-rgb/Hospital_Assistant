"use client";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { ErrorNote, Page } from "@/components/ui";
import { api } from "@/lib/api";

type Signal = { id: number; kind: string; payload: string };
type State = { side: "doctor" | "patient"; with: string; open: boolean; signals: Signal[] };

/** Waits until this browser has found its own addresses, so one message carries them all. */
const gathered = (pc: RTCPeerConnection) => new Promise<void>((done) => {
  if (pc.iceGatheringState === "complete") return done();
  pc.addEventListener("icegatheringstatechange", () => pc.iceGatheringState === "complete" && done());
  setTimeout(done, 3000);
});

export function Call({ back }: { back: string }) {
  const { id } = useParams<{ id: string }>();
  const path = `/appointments/${id}/call`;
  const [joined, setJoined] = useState(false);
  const [agreed, setAgreed] = useState(false);
  const [status, setStatus] = useState("");
  const [error, setError] = useState("");
  const own = useRef<HTMLVideoElement>(null);
  const other = useRef<HTMLVideoElement>(null);
  const stop = useRef<() => void>(() => {});
  useEffect(() => () => stop.current(), []);

  async function join() {
    setError("");
    let media: MediaStream;
    try {
      if (!navigator.mediaDevices) throw new Error();
      media = await navigator.mediaDevices.getUserMedia({ video: true, audio: true });
    } catch {
      return setError("The camera or microphone could not be opened. Allow them in the browser. Video needs localhost or https.");
    }
    let pc: RTCPeerConnection | undefined;
    let seen = 0, live = true, timer: ReturnType<typeof setTimeout>;
    const post = (kind: string, payload = "") => api(path, "POST", { kind, payload });
    const connect = () => {
      pc?.close();
      pc = new RTCPeerConnection();  // no outside server: the two browsers must reach each other directly
      media.getTracks().forEach((t) => pc!.addTrack(t, media));
      pc.ontrack = (e) => { if (other.current) other.current.srcObject = e.streams[0]; };
      pc.onconnectionstatechange = () => setStatus(pc!.connectionState === "connected" ? "Connected" : `Connection: ${pc!.connectionState}`);
      return pc;
    };
    async function handle(signal: Signal, side: State["side"]) {
      if (signal.kind === "join" && side === "doctor") {
        const next = connect();
        await next.setLocalDescription(await next.createOffer());
        await gathered(next);
        await post("offer", next.localDescription!.sdp);
      } else if (signal.kind === "offer") {
        const next = connect();
        await next.setRemoteDescription({ type: "offer", sdp: signal.payload });
        await next.setLocalDescription(await next.createAnswer());
        await gathered(next);
        await post("answer", next.localDescription!.sdp);
      } else if (signal.kind === "answer") {
        await pc?.setRemoteDescription({ type: "answer", sdp: signal.payload });
      } else if (signal.kind === "bye") {
        setStatus("The other person has left");
        if (other.current) other.current.srcObject = null;
      }
    }
    async function poll() {
      try {
        const state = await api<State>(`${path}?after=${seen}`);
        for (const signal of state.signals) {
          seen = signal.id;
          await handle(signal, state.side);
        }
        if (!state.open) setStatus("This appointment is closed");
      } catch (e) { setError((e as Error).message); }
      if (live) timer = setTimeout(poll, 1500);
    }
    try { await post("join"); }
    catch (e) { media.getTracks().forEach((t) => t.stop()); return setError((e as Error).message); }
    stop.current = () => {
      if (!live) return;
      live = false;
      clearTimeout(timer);
      pc?.close();
      media.getTracks().forEach((t) => t.stop());
      void post("bye").catch(() => undefined);
    };
    setJoined(true);
    setStatus("Waiting for the other person");
    if (own.current) own.current.srcObject = media;
    void poll();
  }

  return (
    <Page title="Video visit" hint="Picture and sound go directly between the two browsers and are not recorded. For an emergency call 112 or 108.">
      <ErrorNote message={error} />
      <p role="status" className="font-medium">{status}</p>
      <div className={`grid gap-3 sm:grid-cols-2 ${joined ? "" : "hidden"}`}>
        <video ref={other} autoPlay playsInline aria-label="The other person" className="aspect-video w-full rounded-2xl bg-black" />
        <video ref={own} autoPlay playsInline muted aria-label="You" className="aspect-video w-full rounded-2xl bg-black" />
      </div>
      {joined ? <button className="btn-danger" onClick={() => { stop.current(); setJoined(false); setStatus("You left the visit"); }}>Leave</button> : (
        <div className="card space-y-3">
          <label className="flex gap-2 text-sm"><input type="checkbox" checked={agreed} onChange={(e) => setAgreed(e.target.checked)} />I agree to use my camera and microphone for this visit.</label>
          <button className="btn" disabled={!agreed} onClick={join}>Join the visit</button>
        </div>
      )}
      <Link className="link text-sm" href={back}>Back to appointments</Link>
    </Page>
  );
}
