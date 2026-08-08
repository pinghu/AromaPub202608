# Required packages:
# install.packages(c("ggplot2", "ggforce", "ggrepel", "paletteer", "cowplot"))
library(ggplot2)
library(ggforce)      # geom_mark_hull
library(ggrepel)      # geom_text_repel
library(paletteer)    # paletteer scales
library(cowplot)      # theme_cowplot

# mat: numeric matrix, features in rows, samples in columns
# treatment: factor or character vector, one per sample (column of mat)
# title: plot title (optional)
plot_pca_pc1_pc2 <- function(mat, treatment,
                             title = "PCA: PC1 vs PC2") {
  # Basic checks
  if (!is.matrix(mat)) {
    stop("mat must be a numeric matrix with features in rows and samples in columns.")
  }
  if (length(treatment) != ncol(mat)) {
    stop("length(treatment) must equal ncol(mat).")
  }
  
  # Ensure treatment is a factor
  treatment <- as.factor(treatment)
  
  # Remove features (rows) with zero variance across samples
  row_var <- apply(mat, 1, var, na.rm = TRUE)
  mat_pca <- mat[row_var > 0, , drop = FALSE]
  
  # PCA on samples (transpose: samples are rows)
  pca <- prcomp(t(mat_pca), scale. = TRUE, center = TRUE)
  
  # Scores for PC1 and PC2
  scores <- as.data.frame(pca$x[, 1:2])
  colnames(scores) <- c("PC1", "PC2")
  scores$Label <- treatment  # align naming with your MDS example
  
  # Percent variance explained
  imp <- summary(pca)$importance["Proportion of Variance", 1:2]
  pct <- round(100 * imp, 1)
  
  # Group centroids for labels
  group_labels <- aggregate(
    cbind(PC1, PC2) ~ Label,
    data = scores,
    FUN  = mean
  )
  
  ggplot(scores,
         aes(x = PC1, y = PC2, color = Label, fill = Label)) +
    geom_mark_hull(
      aes(group = Label),
      alpha       = 0.15,
      concavity   = 5,
      expand      = grid::unit(2, "mm"),
      radius      = grid::unit(2, "mm"),
      show.legend = FALSE
    ) +
    geom_point(size = 3, alpha = 0.9) +
    ggrepel::geom_text_repel(
      data  = group_labels,
      aes(x = PC1, y = PC2, label = Label, color = Label),
      box.padding       = grid::unit(0.5, "lines"),
      point.padding     = grid::unit(0.6, "lines"),
      segment.color     = "black",
      segment.size      = 0.3,
      min.segment.length = 0,
      bg.color          = "white",  # text background
      fontface          = "bold",
      size              = 5,
      inherit.aes       = FALSE
    ) +
    scale_color_paletteer_d("rcartocolor::Vivid") +
    scale_fill_paletteer_d("rcartocolor::Vivid") +
    labs(
      title = title,
      x = sprintf("PC1 (%.1f%%)", pct[1]),
      y = sprintf("PC2 (%.1f%%)", pct[2])
    ) +
    theme_cowplot() +
    theme(legend.position = "none")
}


# Usage ---------------------------------------------------------------------------------------

# Example data:
# mat: features in rows, samples in columns
set.seed(1)
mat <- matrix(rnorm(1000), nrow = 100, ncol = 10)  # 100 features x 10 samples
treatment <- rep(c("CTRL", "T1"), each = 5)        # one label per sample

p_pca <- plot_pca_pc1_pc2(mat, treatment,
                          title = "PCA (PC1 vs PC2)")
p_pca