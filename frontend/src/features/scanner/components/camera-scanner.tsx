import { Html5Qrcode } from "html5-qrcode";
import { useEffect, useRef } from "react";

interface CameraScannerProps {
  paused: boolean;
  onDecode: (text: string) => void;
  onCameraError: (message: string) => void;
}

const CONTAINER_ID = "ticketo-scanner-camera";

export function CameraScanner({ paused, onDecode, onCameraError }: CameraScannerProps) {
  const scannerRef = useRef<Html5Qrcode | null>(null);
  const onDecodeRef = useRef(onDecode);
  const onCameraErrorRef = useRef(onCameraError);

  useEffect(() => {
    onDecodeRef.current = onDecode;
    onCameraErrorRef.current = onCameraError;
  }, [onDecode, onCameraError]);

  useEffect(() => {
    const scanner = new Html5Qrcode(CONTAINER_ID, { verbose: false });
    scannerRef.current = scanner;

    scanner
      .start(
        { facingMode: "environment" },
        { fps: 10, qrbox: { width: 260, height: 260 } },
        (decodedText) => onDecodeRef.current(decodedText),
        () => {
          // called continuously while no code is in view — not an error
        },
      )
      .catch(() => {
        onCameraErrorRef.current("Couldn't access the camera. Check the browser's camera permission.");
      });

    return () => {
      scanner
        .stop()
        .then(() => scanner.clear())
        .catch(() => {});
    };
  }, []);

  useEffect(() => {
    const scanner = scannerRef.current;
    if (!scanner) return;
    try {
      if (paused) scanner.pause(true);
      else scanner.resume();
    } catch {
      // scanner isn't running yet — the start() above will catch up
    }
  }, [paused]);

  return <div id={CONTAINER_ID} className="overflow-hidden rounded-md border-2 border-foreground" />;
}
