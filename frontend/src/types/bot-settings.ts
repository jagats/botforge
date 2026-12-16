export type AnswerFormat = "plain" | "paragraphs" | "bullets";

/** Brand-chosen answer style. Mirrors backend BotSettings. */
export interface BotSettings {
  tone: number; // 1 Casual · 2 Friendly · 3 Polite · 4 Professional · 5 Formal
  length: number; // 1 Brief · 2 Balanced · 3 Detailed
  format: AnswerFormat;
  highlight_key_details: boolean;
  use_emojis: boolean;
}

export interface BotSettingsResponse {
  /** Whether the brand's plan includes answer customization. */
  allowed: boolean;
  /** True once the brand has saved its own style. */
  customized: boolean;
  plan: string;
  settings: BotSettings;
}
