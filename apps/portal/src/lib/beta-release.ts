export type BetaPlatform = 'macos-arm64' | 'windows-x64';
export type BetaArtifactAvailability = 'available-publicly';
export type BetaArtifactSigning =
  | 'developer-id-signed-notarized'
  | 'unsigned';

export interface BetaArtifact {
  platform: BetaPlatform;
  platformLabel: string;
  packageLabel: string;
  version: string;
  availableOn: string;
  sourceRevision: string;
  receiptPath: string;
  receiptSha256: string;
  filename: string;
  bytes: number;
  sha256: string;
  downloadUrl: string;
  availability: BetaArtifactAvailability;
  signing: BetaArtifactSigning;
  evidence:
    | 'macos-signed-notarized-local-verification'
    | 'windows-w2-structural-only';
}

export interface BetaRelease {
  channel: string;
  platformSummary: string;
  publicationReceiptPath: string;
  publicationReceiptSha256: string;
  artifacts: BetaArtifact[];
}

/** Exact, hash-bound facts for the direct public-alpha downloads. */
export const betaRelease: BetaRelease = {
  channel: 'Public alpha',
  platformSummary: 'Direct downloads · macOS and Windows',
  publicationReceiptPath:
    'docs/provenance/receipts/cutting-board-notice-repair-publication-2026-08-12.json',
  publicationReceiptSha256:
    'd35ca44b4859d3cb62c2588689bf801f57953938cb7c4a1a3fe1ab080cb8783b',
  artifacts: [
    {
      platform: 'macos-arm64',
      platformLabel: 'Apple silicon · macOS 12 or later',
      packageLabel: 'macOS public-alpha DMG',
      version: '0.1.0',
      availableOn: '2026-08-12',
      sourceRevision: 'b97eec6cdaefdd1ce56faba6039b734feeb33faa',
      receiptPath:
        'docs/provenance/receipts/macos-signed-notarized-cutting-board-notice-repair-2026-08-12.json',
      receiptSha256:
        'ba8efbe2f2f3987e942168b18113bc5e67f82785570f31535cd45f5fca201088',
      filename: 'Cutting-Board-0.1.0-arm64-signed-notarized.dmg',
      bytes: 559209668,
      sha256: '0a98722c8f6eef34d2450520badbbcdf07f8d472aae967cdb62d6947e7f26125',
      downloadUrl:
        'https://pub-d00a690361b94f6593ee777b13773ba2.r2.dev/releases/0.1.0/0a98722c/Cutting-Board-0.1.0-arm64-signed-notarized.dmg',
      availability: 'available-publicly',
      signing: 'developer-id-signed-notarized',
      evidence: 'macos-signed-notarized-local-verification',
    },
    {
      platform: 'windows-x64',
      platformLabel: 'Windows x64',
      packageLabel: 'Windows public-alpha EXE',
      version: '0.1.0',
      availableOn: '2026-08-10',
      sourceRevision: 'ee46629838cef3a019cc90413b34bfbc98e64708',
      receiptPath:
        'docs/provenance/receipts/windows-unsigned-w2-2026-08-10.json',
      receiptSha256:
        'c0d0d96eb34929474d34794a2161f9bd62500f663b4f67b5e844ff4bdec72e1f',
      filename: 'Film-Room-0.1.0-x64-setup.exe',
      bytes: 243113645,
      sha256: '73ebb4f0189775495cf3c0a3a1b44200d9854d6c0888a671fa90c393efb59876',
      downloadUrl:
        'https://pub-d00a690361b94f6593ee777b13773ba2.r2.dev/releases/0.1.0/73ebb4f0/Film-Room-0.1.0-x64-setup.exe',
      availability: 'available-publicly',
      signing: 'unsigned',
      evidence: 'windows-w2-structural-only',
    },
  ],
};
