import { lazy } from "react";

// The scanner pulls in html5-qrcode, a large dependency buyers browsing the
// catalog never need — code-split so its weight only loads on scanner devices.
export const ScannerLayout = lazy(() =>
  import("@/components/layouts/scanner-layout").then((m) => ({ default: m.ScannerLayout })),
);

export const ScannerHomePage = lazy(() =>
  import("@/features/scanner/routes/scanner-home-page").then((m) => ({ default: m.ScannerHomePage })),
);
