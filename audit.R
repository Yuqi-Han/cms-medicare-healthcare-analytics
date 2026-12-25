# Independent checks using base R. Preserve facility IDs as text.
read <- function(x) read.csv(file.path("docs", paste0(x, ".csv")), colClasses="character", na.strings="", check.names=FALSE)
b <- read("bi")
latest <- subset(b, year=="2024")
ct <- subset(latest, area=="CT")
us <- subset(latest, area=="US")
stopifnot(nrow(b)==572, nrow(latest)==52, nrow(ct)==1)
gap <- as.numeric(ct$standard_pc)-as.numeric(us$standard_pc)
stopifnot(abs(gap-453.09)<1e-6)
peers <- subset(latest,area!="US")
stopifnot(rank(-as.numeric(peers$standard_pc),ties.method="min")[peers$area=="CT"]==12)
h <- read("hospitals")
s <- read("reconciliation")
stopifnot(!anyDuplicated(h$ccn),sum(is.na(h$stars))==400,nrow(h)==3044)
for(i in seq_len(nrow(s))){
 z <- h[h$state==s$state[i],]
 stopifnot(nrow(z)==as.numeric(s$facilities[i]),sum(as.numeric(z$medicare))==as.numeric(s$medicare[i]),sum(as.numeric(z$discharges))==as.numeric(s$discharges[i]),sum(!is.na(z$stars))==as.numeric(s$rated[i]))
}
cat("R audit passed. CT standardized gap",gap,"USD. States plus DC",nrow(s),"\n")
