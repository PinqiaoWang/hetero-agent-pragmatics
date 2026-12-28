# Shared figure style, after the EMNLP 2026 refusal paper (upstream-main/analysis/refusal_analysis.Rmd):
# ggplot2 theme_minimal, family colours (Dark2 basis), percentages in tiles, legend at the bottom, fonts embedded
# (cairo_pdf here; the EMNLP script used Ghostscript, which is not installed on this machine).
.libPaths(c(Sys.getenv("R_LIBS_USER"), .libPaths()))
suppressPackageStartupMessages({
  library(ggplot2); library(dplyr); library(tidyr); library(patchwork); library(scales)
})
FAM_LEVELS <- c("openai", "anthropic", "moonshot", "qwen", "zhipu", "minimax", "mistral")
FAM_COL <- c(openai = "#1B9E77", anthropic = "#D95F02", moonshot = "#E7298A", qwen = "#7570B3",
             zhipu = "#66A61E", minimax = "#E6AB02", mistral = "#A6761D")
FAM_NAME <- c(openai = "OpenAI", anthropic = "Anthropic", moonshot = "Moonshot", qwen = "Qwen",
              zhipu = "Zhipu", minimax = "MiniMax", mistral = "Mistral")
MODEL_NAME <- c(openai = "GPT-6.2", anthropic = "Claude Opus 5.5", moonshot = "Kimi K3.1", qwen = "Qwen4-Max",
                zhipu = "GLM-5.4", minimax = "MiniMax-M4", mistral = "Mistral Large 4")
theme_paper <- function(base_size = 8.5) {
  theme_minimal(base_size = base_size) +
    theme(panel.grid.minor = element_blank(), panel.grid.major.y = element_blank(),
          plot.title = element_text(face = "bold", size = base_size + 0.5, hjust = 0),
          plot.subtitle = element_text(size = base_size - 0.5, colour = "grey30", hjust = 0),
          axis.title = element_text(size = base_size - 0.5, colour = "grey25"),
          plot.title.position = "plot", legend.position = "none")
}
save_pdf <- function(p, file, w, h) {
  ggsave(file, p, width = w, height = h, device = cairo_pdf)
  ggsave(sub("\\.pdf$", ".png", file), p, width = w, height = h, dpi = 300, bg = "white")
}
