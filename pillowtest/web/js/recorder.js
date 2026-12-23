// Microphone capture with the phone's sound processing switched off.
import { encodeWav } from "./wav.js";

const PROCESSING = ["echoCancellation", "noiseSuppression", "autoGainControl"];

export async function startRecording() {
  if (!navigator.mediaDevices?.getUserMedia) {
    throw new Error("Recording needs HTTPS or localhost. Upload a WAV file instead.");
  }
  const audio = Object.fromEntries(PROCESSING.map((name) => [name, false]));
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio });
  } catch {
    throw new Error("Microphone not available. Allow access, or upload a WAV file.");
  }
  const context = new AudioContext();
  const chunks = [];
  const release = () => { stream.getTracks().forEach((t) => t.stop()); context.close(); };
  try {
    await context.audioWorklet.addModule(new URL("capture-worklet.js", import.meta.url));
    await context.resume();
    const node = new AudioWorkletNode(context, "pillowtest-capture");
    node.port.onmessage = (event) => chunks.push(event.data);
    context.createMediaStreamSource(stream).connect(node);
    node.connect(context.destination); // the worklet writes no output, so nothing is played
  } catch (error) {
    release();
    throw error;
  }
  const settings = stream.getAudioTracks()[0].getSettings();
  return {
    processed: PROCESSING.filter((name) => settings[name] === true),
    stop() {
      release();
      return encodeWav(chunks, context.sampleRate);
    },
  };
}
