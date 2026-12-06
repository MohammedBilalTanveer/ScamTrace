import { useCallback, useEffect, useRef, useState } from 'react';
import { chooseAudioMimeType } from './audioMime';

export type RecordingError =
  | 'insecure'
  | 'unsupported'
  | 'unsupportedMime'
  | 'permission'
  | 'noDevice'
  | 'deviceBusy'
  | 'recordingFailed'
  | 'fileTooLarge'
  | 'durationLimit'
  | 'tooShort';

interface VoiceRecording {
  blob: Blob | null;
  recording: boolean;
  starting: boolean;
  elapsedSeconds: number;
  error: RecordingError | null;
  start: () => Promise<void>;
  stop: () => void;
  discard: () => void;
}

export function useVoiceRecording(maxSeconds: number, maxBytes: number): VoiceRecording {
  const [blob, setBlob] = useState<Blob | null>(null);
  const [recording, setRecording] = useState(false);
  const [starting, setStarting] = useState(false);
  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const [error, setError] = useState<RecordingError | null>(null);
  const recorderRef = useRef<MediaRecorder | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const startedAtRef = useRef(0);
  const timerRef = useRef<number | null>(null);
  const discardRef = useRef(false);
  const mountedRef = useRef(false);
  const startingRef = useRef(false);

  const releaseTracks = useCallback(() => {
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;
  }, []);

  const clearTimer = useCallback(() => {
    if (timerRef.current !== null) window.clearInterval(timerRef.current);
    timerRef.current = null;
  }, []);

  const stop = useCallback(() => {
    clearTimer();
    releaseTracks();
    const recorder = recorderRef.current;
    if (recorder?.state === 'recording' || recorder?.state === 'paused') recorder.stop();
    else setRecording(false);
  }, [clearTimer, releaseTracks]);

  const discard = useCallback(() => {
    discardRef.current = true;
    stop();
    setBlob(null);
    setElapsedSeconds(0);
    setError(null);
  }, [stop]);

  const start = useCallback(async () => {
    if (startingRef.current || recording) return;
    setBlob(null);
    setError(null);
    setElapsedSeconds(0);
    discardRef.current = false;

    if (!window.isSecureContext) {
      setError('insecure');
      return;
    }
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === 'undefined') {
      setError('unsupported');
      return;
    }
    const mimeType = chooseAudioMimeType(MediaRecorder.isTypeSupported);
    if (!mimeType) {
      setError('unsupportedMime');
      return;
    }

    let stream: MediaStream;
    startingRef.current = true;
    setStarting(true);
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch (reason) {
      if (!mountedRef.current) return;
      const name = reason instanceof DOMException ? reason.name : '';
      setError(
        name === 'NotAllowedError' || name === 'SecurityError'
          ? 'permission'
          : name === 'NotFoundError' || name === 'OverconstrainedError'
            ? 'noDevice'
            : name === 'NotReadableError' || name === 'AbortError'
              ? 'deviceBusy'
              : 'recordingFailed',
      );
      return;
    } finally {
      startingRef.current = false;
      if (mountedRef.current) setStarting(false);
    }
    if (!mountedRef.current) {
      stream.getTracks().forEach((track) => track.stop());
      return;
    }

    try {
      const recorder = new MediaRecorder(stream, { mimeType });
      streamRef.current = stream;
      recorderRef.current = recorder;
      chunksRef.current = [];
      startedAtRef.current = Date.now();
      recorder.ondataavailable = (event) => {
        if (!event.data.size) return;
        const nextSize = chunksRef.current.reduce((total, chunk) => total + chunk.size, 0)
          + event.data.size;
        if (nextSize > maxBytes) {
          discardRef.current = true;
          setError('fileTooLarge');
          stop();
          return;
        }
        chunksRef.current.push(event.data);
      };
      recorder.onerror = () => {
        discardRef.current = true;
        setError('recordingFailed');
        stop();
      };
      recorder.onstop = () => {
        releaseTracks();
        clearTimer();
        if (mountedRef.current) setRecording(false);
        if (!mountedRef.current || discardRef.current) return;
        const result = new Blob(chunksRef.current, { type: recorder.mimeType || mimeType });
        if (result.size < 1024) {
          setError('tooShort');
          return;
        }
        setBlob(result);
      };
      recorder.start(1000);
      setRecording(true);
      timerRef.current = window.setInterval(() => {
        const elapsed = Math.floor((Date.now() - startedAtRef.current) / 1000);
        setElapsedSeconds(elapsed);
        if (elapsed >= maxSeconds) {
          setError('durationLimit');
          stop();
        }
      }, 250);
    } catch {
      stream.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
      recorderRef.current = null;
      setError('unsupportedMime');
    }
  }, [clearTimer, maxBytes, maxSeconds, recording, releaseTracks, stop]);

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
      discardRef.current = true;
      clearTimer();
      releaseTracks();
      const recorder = recorderRef.current;
      if (recorder?.state === 'recording' || recorder?.state === 'paused') recorder.stop();
    };
  }, [clearTimer, releaseTracks]);

  return { blob, recording, starting, elapsedSeconds, error, start, stop, discard };
}
