import { setAudioModeAsync, useAudioPlayer, useAudioPlayerStatus } from 'expo-audio';
import { useNavigation } from 'expo-router';
import { useCallback, useEffect, useState } from 'react';
import { AppState } from 'react-native';

const OPTIONS = { updateInterval: 100 };

/** Someone who opens a recap wants to hear it, also with the ringer off and music on */
const LISTENING = {
  allowsRecording: false,
  playsInSilentMode: true,
  interruptionMode: 'doNotMix',
} as const;

export type Playback = {
  position: number;
  playing: boolean;
  ended: boolean;
  /** They tapped Play, and it did not work */
  broken: boolean;
  toggle: () => void;
  replay: () => void;
};

/**
 * Plays the sound of a recap. It starts by itself, because the tap that opened the recap asked
 * for that. A browser may refuse, for example after a reload: then it waits for a tap on Play.
 */
export function usePlayback(sound: string | number): Playback {
  const player = useAudioPlayer(sound, OPTIONS);
  const status = useAudioPlayerStatus(player);
  const navigation = useNavigation();
  const [tapped, setTapped] = useState(false);
  // Some phones stop a moment before the end that they gave
  const atEnd = status.duration > 0 && status.currentTime >= status.duration - 0.2;
  const ended = !status.playing && (status.didJustFinish || atEnd);

  useEffect(() => {
    let left = false;
    void setAudioModeAsync(LISTENING)
      .catch(() => {})
      .then(() => {
        // Never talk from a screen that nobody looks at
        if (!left && navigation.isFocused() && AppState.currentState !== 'background') {
          player.play();
        }
      });
    const stop = navigation.addListener('blur', () => player.pause());
    return () => {
      left = true;
      stop();
    };
  }, [player, navigation]);

  const replay = useCallback(() => {
    setTapped(true);
    // Not waited for: a browser allows sound only right after a tap
    void player.seekTo(0).catch(() => {});
    player.play();
  }, [player]);

  const toggle = () => {
    setTapped(true);
    if (status.playing) player.pause();
    else if (ended) replay();
    else player.play();
  };

  return {
    position: status.currentTime,
    playing: status.playing,
    ended,
    // Before a tap, it is only a browser that does not let sound start by itself
    broken: tapped && !status.playing && Boolean(status.error),
    toggle,
    replay,
  };
}
