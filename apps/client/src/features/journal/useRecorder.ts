import {
  RecordingPresets,
  requestRecordingPermissionsAsync,
  setAudioModeAsync,
  useAudioRecorder,
} from 'expo-audio';
import { useCallback, useEffect, useRef, useState } from 'react';

/** Agreed in docs/api-contract.md. The backend refuses anything longer */
export const MAX_SECONDS = 180;
const WARN_SECONDS = 15;
export const LEVELS_SHOWN = 40;
const TICK_MS = 90;

/** One voice needs one channel and little data, so weak connections can cope */
const QUALITY = {
  ...RecordingPresets.HIGH_QUALITY,
  isMeteringEnabled: true,
  numberOfChannels: 1,
  bitRate: 64_000,
  web: { mimeType: 'audio/webm;codecs=opus', bitsPerSecond: 64_000 },
};

export type RecorderPhase =
  | 'idle'
  /** The browser or phone is asking to use the microphone */
  | 'asking'
  | 'recording'
  | 'saving'
  /** They said no to the microphone */
  | 'refused'
  /** There is no microphone, or it could not start */
  | 'broken';

export type Recorded = { uri: string; seconds: number };

/** Quiet is about -50 dB and loud speech about -10 dB. Gives 0 to 1 */
const loudness = (decibels: number) => Math.min(1, Math.max(0, (decibels + 50) / 40));

export function useRecorder(onRecorded: (recorded: Recorded) => Promise<void>) {
  const recorder = useAudioRecorder(QUALITY);
  const [phase, setPhase] = useState<RecorderPhase>('idle');
  const [seconds, setSeconds] = useState(0);
  const [levels, setLevels] = useState<number[]>([]);
  // Changes on every start and cancel, so an old answer about the microphone is ignored
  const attempt = useRef(0);

  const start = useCallback(async () => {
    const mine = ++attempt.current;
    setSeconds(0);
    setLevels([]);
    setPhase('asking');
    try {
      const { granted } = await requestRecordingPermissionsAsync();
      if (mine !== attempt.current) return;
      if (!granted) {
        setPhase('refused');
        return;
      }
      await setAudioModeAsync({ allowsRecording: true, playsInSilentMode: true });
      await recorder.prepareToRecordAsync();
      recorder.record();
      if (mine !== attempt.current) {
        await recorder.stop();
        return;
      }
      setPhase('recording');
    } catch {
      if (mine === attempt.current) setPhase('broken');
    }
  }, [recorder]);

  const stop = useCallback(async () => {
    setPhase('saving');
    const length = recorder.getStatus().durationMillis / 1000;
    try {
      await recorder.stop();
      await setAudioModeAsync({ allowsRecording: false });
      if (!recorder.uri) throw new Error('No recording');
      await onRecorded({ uri: recorder.uri, seconds: Math.round(length) });
      setPhase('idle');
    } catch {
      setPhase('broken');
    }
  }, [recorder, onRecorded]);

  const cancel = useCallback(() => {
    attempt.current++;
    setPhase('idle');
    if (recorder.isRecording) recorder.stop().catch(() => {});
  }, [recorder]);

  useEffect(() => {
    if (phase !== 'recording') return;
    const timer = setInterval(() => {
      const { durationMillis, metering } = recorder.getStatus();
      setSeconds(durationMillis / 1000);
      setLevels((all) => [...all, loudness(metering ?? -160)].slice(-LEVELS_SHOWN));
      if (durationMillis >= MAX_SECONDS * 1000) void stop();
    }, TICK_MS);
    return () => clearInterval(timer);
  }, [phase, recorder, stop]);

  // Leaving the screen turns the microphone off
  useEffect(
    () => () => {
      attempt.current++;
      try {
        if (recorder.isRecording) recorder.stop().catch(() => {});
      } catch {
        // On a phone the recorder is already gone, and it stopped by itself
      }
    },
    [recorder],
  );

  const secondsLeft = Math.ceil(MAX_SECONDS - seconds);
  return {
    phase,
    seconds,
    levels,
    secondsLeft: secondsLeft <= WARN_SECONDS ? secondsLeft : null,
    start,
    stop,
    cancel,
  };
}
