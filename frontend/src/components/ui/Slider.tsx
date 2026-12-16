"use client";

import React from "react";

export interface SliderProps {
  /** Current value, between `min` and `min + marks.length - 1`. */
  value: number;
  onChange: (value: number) => void;
  /** One label per stop, left to right. The first stop has value `min`. */
  marks: string[];
  min?: number;
  disabled?: boolean;
  ariaLabel: string;
}

/** A stepped slider with a labelled stop under each position (labels are clickable). */
export const Slider: React.FC<SliderProps> = ({
  value,
  onChange,
  marks,
  min = 1,
  disabled = false,
  ariaLabel,
}) => {
  const max = min + marks.length - 1;

  return (
    <div className="space-y-2">
      <input
        type="range"
        min={min}
        max={max}
        step={1}
        value={value}
        disabled={disabled}
        aria-label={ariaLabel}
        aria-valuetext={marks[value - min]}
        onChange={(e) => onChange(Number(e.target.value))}
        className="w-full h-2 cursor-pointer accent-[#40916c] disabled:opacity-50 disabled:cursor-not-allowed"
      />
      <div className="flex justify-between">
        {marks.map((label, i) => {
          const stop = min + i;
          const selected = stop === value;
          return (
            <button
              key={label}
              type="button"
              disabled={disabled}
              onClick={() => onChange(stop)}
              className={`text-[11px] transition-colors disabled:cursor-not-allowed ${
                selected
                  ? "font-bold text-[#1b4332]"
                  : "text-[#6b8f7e] hover:text-[#1b4332]"
              }`}
            >
              {label}
            </button>
          );
        })}
      </div>
    </div>
  );
};
