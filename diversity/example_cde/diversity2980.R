rm(list=ls())
args <- commandArgs(trailingOnly = TRUE)
filename<- args[1]
filename="metaphlan.estimated_count.filtered.7"

#-- could not do beta analysis as some empty can I add 1 to all 

test <- read.table(filename, header = TRUE, row.names = 1, sep="\t")
# Find the index of the column with the name "Undetermined_S0.metaphlan4"
#column_index <- which(colnames(test) == "Undetermined_S0.metaphlan4")

# Remove thecolumn_index column
#test <- test[, -column_index]
test[is.na(test)]<-0
d=dim(test)
d
X=apply(test, 1, sum)
test_filter2=test[(X/d[2] >=10),]

test_d=data.frame(t(test_filter2))
dim(test_d)
min(apply(test_d, 1, sum))


library(vegan)
# Turn percent cover to relative abundance by dividing each value by sample
# total abundance
test_a <- decostand(test_d, method = "total")
# check total abundance in each sample
#apply(test_a, 1, sum) ### this is just for confirmation
#------------------------------------------
write.table(t(test_a), file =paste0(filename, "recal.Percent.RShort"), col.names=TRUE, row.names=TRUE, sep = "\t")

Cname=rownames(test_d)

Clen=length(Cname) ##there are 3 annotation columns

splitname<-strsplit(Cname, "_")

Panelist=rep("NA", Clen)
Visit=rep("NA", Clen)
BodySite=rep("NA", Clen)
flowcell=rep("NA", Clen)
scanOrder=rep("NA", Clen)

for(mm in  1:Clen ){
  Panelist[mm]=splitname[[mm]][3]
  Visit[mm]=splitname[[mm]][4]
  BodySite[mm]=splitname[[mm]][6]
  scanOrder[mm]=splitname[[mm]][7]
  flowcell[mm]=splitname[[mm]][2]
}
SiteName=BodySite
SiteName[BodySite=="1"]="1MonsPubis"
SiteName[BodySite=="2"]="2BikiniLegCrease"
SiteName[BodySite=="3"]="3OutsideLabiaMajora"
SiteName[BodySite=="4"]="4OutsideLabiaMinora"
SiteName[BodySite=="5"]="5Perineum"
SiteName[BodySite=="6"]="6Perianal"
SiteName[BodySite=="7"]="7Introitus"
SiteName[BodySite=="8"]="8Vaginal"
SiteName[Visit=="Control"]="Control"
#Visit[Visit=="NA"]="Control"

SiteVisit=paste0(SiteName,".",Visit )
SiteVisitID=paste0(BodySite,".",Visit, ".", Panelist)

library(stringr)

library(ggplot2)

#https://stackoverflow.com/questions/30057765/histogram-ggplot-show-count-label-for-each-bin-for-each-category

shannon<-diversity(test_d)
simp<-diversity(test_d, "simpson")
invsimp<-diversity(test_d, "inv")
## Unbiased Simpson (Hurlbert 1971, eq. 5) with rarefy:
unbias.simp <- rarefy(test_d, 2) - 1
## Fisher alpha
#fisher <- fisher.alpha(test_d)
####observed species
observed<-apply(test_d>0,1,sum)
N <- apply(test_d,1,sum)
###Richness Index#####
Menhinick_index<-observed/sqrt(N)
Margalef_index <-(observed-1)/log(N)
#unbias.simp
mydata=data.frame(shannon,simp,invsimp,  observed, Menhinick_index, Margalef_index, SiteName,BodySite,Panelist, Visit, scanOrder, flowcell, SiteVisit, SiteVisitID)
               

write.table(t(mydata), file =paste0(filename, "alphadiversity.RShort"), col.names=TRUE, row.names=TRUE, sep = "\t")

saveRDS(mydata,paste0(filename, ".diversitydata"))
saveRDS(test_d,paste0(filename,".test_d"))



library(ggplot2)

#https://www.datanovia.com/en/blog/ggpubr-how-to-add-p-values-generated-elsewhere-to-a-ggplot/
library(tidyverse)
library(ggpubr)
library(rstatix)


png(filename=paste0(filename,"shannon.Site.ttest.png"), height = 1200, width = 1500,res = 80)
stat.test <- mydata %>%
  #group_by(Country) %>%
  t_test(shannon ~ SiteName) %>%
  #adjust_pvalue() %>%
  mutate(y.position = 4.5)
bxp <- ggboxplot(mydata, x = "SiteName", y = "shannon", fill = "SiteName")
bxp + stat_pvalue_manual(stat.test,   label = "p", tip.length = 0.01, step.increase = 0.1) +
  theme(legend.position = "none") +ggtitle(paste0(filename,"shannon.Site.ttest"))
dev.off()


png(filename=paste0(filename,"shannon.Site.wilcox.png"), height = 1200, width = 1200,res = 80)
stat.test <- mydata %>%
  #group_by(Country) %>%
  wilcox_test(shannon ~ SiteName) %>%
  #adjust_pvalue() %>%
  mutate(y.position = 4.5)
bxp <- ggboxplot(mydata, x = "SiteName", y = "shannon", fill  = "SiteName")
bxp + stat_pvalue_manual(stat.test,   label = "p", tip.length = 0.01, step.increase = 0.1)+
  theme(legend.position = "none") +ggtitle(paste0(filename,"shannon.Site.wilcox"))
dev.off()

png(filename=paste0(filename,"shannon.Visit.wilcox.png"), width=600, height = 1200)
stat.test <- mydata %>%
  #group_by(Country) %>%
  wilcox_test(shannon ~ Visit) %>%
  #adjust_pvalue() %>%
  mutate(y.position = 4.5)
bxp <- ggboxplot(mydata, x = "Visit", y = "shannon", fill = "Visit")
bxp + stat_pvalue_manual(stat.test,   label = "p", tip.length = 0.01, step.increase = 0.08)+
  theme(legend.position = "none") +ggtitle(paste0(filename,"shannon.Visit.wilcox"))
dev.off()

png(filename=paste0(filename,"shannon.SiteVisit.wilcox.png"), width=6000, height = 3200)
stat.test <- mydata %>%
  #group_by(Country) %>%
  wilcox_test(shannon ~ SiteVisit) %>%
  #adjust_pvalue() %>%
  mutate(y.position = 4.5)
bxp <- ggboxplot(mydata, x = "SiteVisit", y = "shannon", fill = "SiteName")
bxp + stat_pvalue_manual(stat.test,   label = "p", tip.length = 0.01, step.increase = 0.08)+
  theme(legend.position = "none") +ggtitle(paste0(filename,"shannon.SiteVisit.wilcox"))
dev.off()

wilcox.shannon <- pairwise.wilcox.test(mydata$shannon, 
                                       mydata$SiteVisit, 
                                       p.adjust.method = "BH")
tab.shannon <- wilcox.shannon$p.value %>%
  as.data.frame() %>%
  tibble::rownames_to_column(var = "group1") %>%
  gather(key="group2", value="p.adj", -group1) %>%
  na.omit()
print("shannon -- SiteVist wilcoxon adjustp")
tab.shannon


wilcox.shannon <- pairwise.wilcox.test(mydata$shannon, 
                                       mydata$SiteName, 
                                       p.adjust.method = "BH")
tab.shannon <- wilcox.shannon$p.value %>%
  as.data.frame() %>%
  tibble::rownames_to_column(var = "group1") %>%
  gather(key="group2", value="p.adj", -group1) %>%
  na.omit()
print("shannon -- BodySite wilcoxon adjustp")
tab.shannon


wilcox.shannon <- pairwise.wilcox.test(mydata$shannon, 
                                       mydata$Visit, 
                                       p.adjust.method = "BH")
tab.shannon <- wilcox.shannon$p.value %>%
  as.data.frame() %>%
  tibble::rownames_to_column(var = "group1") %>%
  gather(key="group2", value="p.adj", -group1) %>%
  na.omit()
print("shannon -- Visit wilcoxon adjustp")
tab.shannon

wilcox.shannon <- pairwise.wilcox.test(mydata$shannon, 
                                       mydata$Panelist, 
                                       p.adjust.method = "BH")
tab.shannon <- wilcox.shannon$p.value %>%
  as.data.frame() %>%
  tibble::rownames_to_column(var = "group1") %>%
  gather(key="group2", value="p.adj", -group1) %>%
  na.omit()
print("shannon -- PanelistID wilcoxon adjustp")
tab.shannon

########################################################################






############Step1 Facet Plot without Stat####################
# Define the order of sites from 1 to 8
site_order <- c("1", "2", "3", "4", "5", "6", "7", "8")
# Convert the "BodySite" column to a factor with the desired order
mydata$BodySite <- factor(mydata$BodySite, levels = site_order)
# Generate the plot without adding statistics and without the legend
bxp <- ggboxplot(mydata, x = "BodySite", y = "shannon", fill = "BodySite", facet.by = "Visit") +
  theme(legend.position = "none") +  # Remove the legend
  ggtitle(paste0(filename, "shannon.SitebyVisit"))  # Add plot title
# Save the plot with specified width and height
png(filename = paste0(filename, "shannon.SitebyVisit.png"), width = 1800, height = 800)
print(bxp)
dev.off()
##########################################

bxp <- ggboxplot(mydata, x = "BodySite", y = "shannon", fill="SiteName") +
  #theme(legend.position = "none") +  # Remove the legend
  ggtitle(paste0(filename, "shannon.Site"))  # Add plot title
# Save the plot with specified width and height
png(filename = paste0(filename, "shannon.Site.png"), width = 600, height = 600)
print(bxp)
dev.off()

########################################################
# Define the order of visits from V2 to V8
visit_order <- c("V2", "V3", "V4", "V5", "V6", "V7", "V8", "NA")
# Convert the "Visit" column to a factor with the desired order
mydata$Visit <- factor(mydata$Visit, levels = visit_order)
# Generate the plot without adding statistics and without the legend
bxp <- ggboxplot(mydata, x = "Visit", y = "shannon", fill = "SiteName", facet.by = "SiteName") +
  theme(legend.position = "none") +  # Remove the legend
  ggtitle(paste0(filename, "shannon.VisitbySite"))  # Add plot title
# Save the plot with specified width and height
png(filename = paste0(filename, "shannon.VisitbySite.png"), width = 1800, height = 800)
print(bxp)
dev.off()
#########################################################
bxp <- ggboxplot(mydata, x = "Visit", y = "shannon", fill="Visit") +
  theme(legend.position = "none") +  # Remove the legend
  ggtitle(paste0(filename, "shannon.Visit"))  # Add plot title
# Save the plot with specified width and height
png(filename = paste0(filename, "shannon.Visit.png"), width = 600, height = 600)
print(bxp)
dev.off()
#########################################




















KP_Visit=kruskal.test(shannon ~ Visit, data = mydata)$p.value
KP_SiteName=kruskal.test(shannon ~SiteName, data = mydata)$p.value
KP_SiteVisit=kruskal.test(shannon ~ SiteVisit, data = mydata)$p.value
KP_Sid=kruskal.test(shannon ~Panelist, data = mydata)$p.value
KP_Flowcell=kruskal.test(shannon ~flowcell, data = mydata)$p.value
print(paste0("KP_Flowcell=", KP_Flowcell, "; KP_BodySite=", KP_SiteName,"; KP_SiteVisit=", KP_SiteVisit,"; KP_Visit=", KP_Visit, "; KP_Sid=", KP_Sid
     ))
#[1] "KP_Flowcell=0.0168314149604482; KP_BodySite=4.4311164509156e-102; KP_SiteVisit=1.43424252711458e-74; KP_Visit=0.97594948828711; KP_Sid=4.49587010529006e-30"
#"KP_Flowcell=0.017; KP_BodySite=4.43e-102; KP_SiteVisit=1.43e-74; KP_Visit=0.98; KP_Sid=4.50e-30"
#########################beta diversity#################################
x<-test_d+1 ###to avoid 0 
beta_dist <- vegdist(x, index = "bray")
mds <- metaMDS(beta_dist)
mds_data <- cbind(as.data.frame(mds$points), mydata)
mds_data$SampleID <- rownames(mds_data)

library(stringr)
library(ggplot2)
png(filename=paste0(filename,".beta.Visit.png"),  width=600, height=380)
p1<-ggplot(mds_data, aes(x = MDS1, y = MDS2, color = Visit)) +geom_point(size=1)+theme_bw()+stat_chull(aes(color=Visit, fill=Visit), alpha=0.1, geom="polygon")
print(p1)
dev.off()

png(filename=paste0(filename,".beta.VisitbySite.png"),  width=1800, height=480)
p1<-ggplot(mds_data, aes(x = MDS1, y = MDS2, color = Visit)) +geom_point(size=3)+theme_bw()+
  stat_chull(aes(color=Visit, fill=Visit), alpha=0.1, geom="polygon")+ facet_grid(. ~ SiteName)
print(p1)
dev.off()

 
png(filename=paste0(filename,".beta.Site.png"),  width=1000, height=880)
p1<-ggplot(mds_data, aes(x = MDS1, y = MDS2, color = SiteName)) +geom_point(size=3)+theme_bw()+
  stat_chull(aes(color=SiteName, fill=SiteName), alpha=0.1, geom="polygon")
print(p1)
dev.off()

png(filename=paste0(filename,".beta.SitebyVisit.png"),  width=3800, height=380)
p1<-ggplot(mds_data, aes(x = MDS1, y = MDS2, color = SiteName)) +geom_point(size=3)+theme_bw()+
  stat_chull(aes(color=SiteName, fill=SiteName), alpha=0.1, geom="polygon")+ facet_grid(. ~ Visit)
print(p1)
dev.off()



# ######################################
# # Identify missing or invalid values
# 
# bc.dist <- vegdist(test_d, method = "bray", na.rm = TRUE) 
# any_na <- any(is.na(bc.dist))
# any_nan <- any(is.nan(bc.dist))
# any_inf <- any(is.infinite(bc.dist))
# 
# # Remove infinite values
# bc.dist <- bc.dist[is.na(bc.dist)]
# bc.dist <- bc.dist[is.finite(bc.dist)]
# # Remove not-a-number values
# bc.dist <- bc.dist[!is.nan(bc.dist)]
# # Cluster the communities
# bc.clust <- hclust(bc.dist, method = "average")
# 
# # Check the dimensions and structure of your data
# dim(bc.dist)
# str(bc.dist)
# 
# 
# png(filename=paste0(filename,".beta.SitebyVisit.jaccard.png"),  width=2800, height=380)
# p1<-ggplot(mds_data, aes(x = MDS1, y = MDS2, color = SiteName)) +geom_point(size=3)+theme_bw()+
#   stat_chull(aes(color=SiteName, fill=SiteName), alpha=0.1, geom="polygon")+ facet_grid(. ~ Visit)
# print(p1)
# dev.off()
# 
# 
# 
# 
# #print("all samples")
# # calculate Bray-Curtis distance among samples

# bc.dist <- vegdist(test_d, method = "bray", na.rm = TRUE)  # This removes missing values
# #bc.dist <- vegdist(test_d2, method = "bray")
# #cluster communities using average-linkage algorithm
# bc.clust <- hclust(bc.dist, method = "average")
# 
# 
# 
# # plot cluster diagram
# png(filename=paste0(filename,".bray-Curtis-cluster.png"), width=8000, height=2000)
# plot(bc.clust, ylab = "Bray-Curtis dissimilarity")
# dev.off()
# bc.dist <- vegdist(test_d, method = "bray", na.rm = TRUE)
# print("adonis result bc.dist ~ SiteName")
# adonis2(bc.dist ~ SiteName)
# #p=0.015 *
# 
# test.adonis <- adonis(bc.dist ~ SiteName)
# test.adonis <- as.data.frame(test.adonis$aov.tab)
# test.adonis
# #p=0.001
###################################################################
#PAIRWISE PERMANOVA
cbn <- combn(x=unique(SiteName), m = 2)
p <- c()

for(i in 1:ncol(cbn)){
  ps.subs <- x [c(SiteName %in% cbn[,i]), ]
  metadata_sub <- mds_data[c(SiteName %in% cbn[,i]), ]
  
  permanova_pairwise <- adonis(vegdist(ps.subs, method = "bray") ~ metadata_sub$SiteName)
  p <- c(p, permanova_pairwise$aov.tab$`Pr(>F)`[1])
}

p.adj <- p.adjust(p, method = "BH")
p.table <- cbind.data.frame(cbn[1,],cbn[2,] ,p=p, p.adj=p.adj)
p.table
# Output the results to a file
write.table(p.table, "beta_site_adinos.txt", sep = "\t", quote = FALSE)

# ###############################################################
# x=unique(Visit)
# x <- x[x != "Control"]
# 
# cbn <- combn(x, m = 2)
# p <- c()
# Visit2 <-Visit[Visit != "Control"]
# for(i in 1:ncol(cbn)){
#   ps.subs <- x [c(Visit2 %in% cbn[,i]), ]
#   # Check if there are enough levels in 'Visit' for contrast
#   unique_visits <- unique(ps.subs$Visit)
#   if (length(unique_visits) < 2) {
#     warning("Insufficient contrast in 'Visit' variable. Skipping calculation for column ", i)
#     next
#   }
#   
#   metadata_sub <- mds_data[c(Visit %in% cbn[,i]), ]
#   permanova_pairwise <- adonis(vegdist(ps.subs, method = "bray") ~ Visit, data = ps.subs)
#   
#   permanova_pairwise <- adonis(vegdist(ps.subs, method = "bray") ~ metadata_sub$Visit)
#   p <- c(p, permanova_pairwise$aov.tab$`Pr(>F)`[1])
# }
# 
# p.adj <- p.adjust(p, method = "BH")
# p.table <- cbind.data.frame(cbn[1,],cbn[2,] ,p=p, p.adj=p.adj)
# p.table
# write.table(p.table, "beta_Visit_adinos.txt", sep = "\t", quote = FALSE)


# cbn <- combn(x=unique(SiteVisit), m = 2)
# p <- c()
# 
# for(i in 1:ncol(cbn)){
#   ps.subs <- x [c(SiteVisit %in% cbn[,i]), ]
#   metadata_sub <- mds_data[c(SiteVisit %in% cbn[,i]), ]
#   permanova_pairwise <- adonis(vegdist(ps.subs, method = "bray") ~ metadata_sub$SiteVisit)
#   p <- c(p, permanova_pairwise$aov.tab$`Pr(>F)`[1])
# }
# 
# p.adj <- p.adjust(p, method = "BH")
# p.table <- cbind.data.frame(cbn[1,],cbn[2,] ,p=p, p.adj=p.adj)
# p.table
# write.table(p.table, "beta_SiteVisit_adonis.txt", sep = "\t", quote = FALSE)
