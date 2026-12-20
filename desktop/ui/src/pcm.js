// Package the audio processor with the desktop UI.
class PCM extends AudioWorkletProcessor {
  process(inputs) {
    const frame = inputs[0]?.[0]
    if (frame) this.port.postMessage(frame)
    return true
  }
}
registerProcessor('pcm', PCM)
