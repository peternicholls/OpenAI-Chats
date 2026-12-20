// Prism grammar for code fences labelled with a general assembly language.
// Explicit architecture names continue to use Prism's own grammars.
export const assemblySyntax = Object.assign(
    (prism: { languages: Record<string, unknown> }) => {
        prism.languages.archiveassembly = {
            comment: /;[^\n]*|\/\/[^\n]*/,
            string: /(["'])(?:\\.|(?!\1)[^\\\r\n])*\1/,
            directive: {
                pattern: /%\w+|(^\s*)\.[a-z][\w.]*/im,
                lookbehind: true,
                alias: "keyword",
            },
            label: {
                pattern: /(^\s*)[a-z_.$][\w.$]*:/im,
                lookbehind: true,
                alias: "function",
            },
            instruction: {
                pattern: /\b(?:mov|movzx|movsx|lea|add|adc|sub|sbc|mul|imul|div|idiv|and|or|xor|eor|not|neg|inc|dec|cmp|test|shl|shr|sal|sar|rol|ror|push|pop|call|ret|jmp|je|jne|jz|jnz|jg|jge|jl|jle|ja|jb|nop|int|syscall|lda|ldx|ldy|sta|stx|sty|tax|txa|tay|tya|inx|iny|dex|dey|bne|beq|bpl|bmi|bcc|bcs|jsr|rts|rti|brk|clc|sec|ldr|str|ldp|stp|bl|br|b\.[a-z]+)\b/i,
                alias: "keyword",
            },
            register: {
                pattern: /\b(?:[re]?[abcd]x|[abcd][hl]|[re]?(?:sp|bp|si|di)|r\d+[bwd]?|[wx]\d+|sp|pc|[axy])\b/i,
                alias: "variable",
            },
            number: /#?\$[\da-f]+\b|\b(?:0x[\da-f]+|0b[01]+|\d+)[\da-f]*\b/i,
            operator: /[#%+\-*/=]/,
            punctuation: /[\[\](),:]/,
        };
    },
    { displayName: "archiveassembly" }
);

export function highlightLanguage(language: string): string {
    return /^(?:asm|assembly|x86asm|x86|nasm|gas|masm)$/i.test(language)
        ? "archiveassembly"
        : language.toLowerCase();
}
