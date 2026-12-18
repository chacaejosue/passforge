import { SPANISH_WORDS } from "./wordlist";

export type GeneratorMode = "password" | "passphrase" | "token";
export type TokenFormat = "hex" | "urlsafe" | "uuid4";

export const MIN_PASSWORD_LEN = 12;
export const MAX_PASSWORD_LEN = 128;
export const MIN_WORDS = 4;
export const MAX_WORDS = 16;
export const ALLOWED_SEPARATORS = ["-", ".", "_", " "] as const;
export const TOKEN_BYTE_OPTIONS = [16, 32, 48, 64] as const;
export const GUESSES_PER_SECOND = 100_000_000_000;

export const AMBIGUOUS_CHARS = new Set(["I", "l", "1", "O", "0"]);
export const SAFE_SYMBOLS = "!@#$%^&*()-_=+[]{}.,:?";
const FULL_SYMBOLS = "!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~";

export interface PasswordOptions {
  lowercase: boolean;
  uppercase: boolean;
  digits: boolean;
  symbols: boolean;
  exclude_ambiguous: boolean;
  safe_symbols: boolean;
}

export interface PassphraseOptions {
  words: number;
  separator: string;
  capitalize: boolean;
  include_number: boolean;
}

export interface TokenOptions {
  format: TokenFormat;
  bytes_length: number;
}

export const buildPasswordPools = (options: PasswordOptions): { pools: string[]; alphabetSize: number } => {
  const raw: string[] = [];
  if (options.lowercase) raw.push("abcdefghijklmnopqrstuvwxyz");
  if (options.uppercase) raw.push("ABCDEFGHIJKLMNOPQRSTUVWXYZ");
  if (options.digits) raw.push("0123456789");
  if (options.symbols) raw.push(options.safe_symbols ? SAFE_SYMBOLS : FULL_SYMBOLS);

  const pools = options.exclude_ambiguous
    ? raw
        .map((pool) =>
          Array.from(pool)
            .filter((ch) => !AMBIGUOUS_CHARS.has(ch))
            .join("")
        )
        .filter(Boolean)
    : raw;

  return { pools, alphabetSize: pools.join("").length };
};

export const calculateEntropy = (length: number, alphabetSize: number): number =>
  length > 0 && alphabetSize > 1 ? Math.round(length * Math.log2(alphabetSize) * 10) / 10 : 0;

export const calculatePassphraseEntropy = (words: number, includeNumber: boolean): number => {
  if (words <= 0) return 0;
  const base = words * Math.log2(SPANISH_WORDS.length);
  return Math.round((includeNumber ? base + Math.log2(100) : base) * 10) / 10;
};

export const calculateTokenEntropy = (format: TokenFormat, bytesLength: number): number =>
  format === "uuid4" ? 122 : bytesLength * 8;

export const calculateExhaustiveYears = (entropyBits: number): number => {
  if (entropyBits <= 0) return 0;
  const seconds = Math.pow(2, Math.min(entropyBits, 1000)) / GUESSES_PER_SECOND;
  return Math.round((seconds / (60 * 60 * 24 * 365.25)) * 10) / 10;
};

// Evita sesgo de módulo mediante rechazo en uint32
const cryptoRandomInt = (maxExclusive: number): number => {
  const buffer = new Uint32Array(1);
  const limit = Math.floor(0x100000000 / maxExclusive) * maxExclusive;
  let value = 0;
  do {
    window.crypto.getRandomValues(buffer);
    value = buffer[0];
  } while (value >= limit);
  return value % maxExclusive;
};

export const generateLocalPassword = (length: number, options: PasswordOptions): string => {
  const { pools } = buildPasswordPools(options);
  if (pools.length === 0) return "";

  const chars = pools.map((pool) => pool[cryptoRandomInt(pool.length)]);
  const alphabet = pools.join("");
  for (let i = chars.length; i < length; i++) {
    chars.push(alphabet[cryptoRandomInt(alphabet.length)]);
  }
  for (let i = chars.length - 1; i > 0; i--) {
    const j = cryptoRandomInt(i + 1);
    [chars[i], chars[j]] = [chars[j], chars[i]];
  }
  return chars.join("");
};

export const generateLocalPassphrase = (options: PassphraseOptions): string => {
  const chosen: string[] = [];
  for (let i = 0; i < options.words; i++) {
    const word = SPANISH_WORDS[cryptoRandomInt(SPANISH_WORDS.length)];
    chosen.push(options.capitalize ? word.charAt(0).toUpperCase() + word.slice(1) : word);
  }
  if (options.include_number) {
    chosen.push(String(cryptoRandomInt(100)).padStart(2, "0"));
  }
  return chosen.join(options.separator);
};

export const generateLocalToken = (options: TokenOptions): string => {
  if (options.format === "uuid4") {
    if (typeof window.crypto.randomUUID === "function") {
      return window.crypto.randomUUID();
    }
    const bytes = new Uint8Array(16);
    window.crypto.getRandomValues(bytes);
    bytes[6] = (bytes[6] & 0x0f) | 0x40;
    bytes[8] = (bytes[8] & 0x3f) | 0x80;
    const hex = Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
    return `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`;
  }

  const bytes = new Uint8Array(options.bytes_length);
  window.crypto.getRandomValues(bytes);

  if (options.format === "hex") {
    return Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
  }

  let binary = "";
  for (let i = 0; i < bytes.length; i++) {
    binary += String.fromCharCode(bytes[i]);
  }
  return btoa(binary).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
};
