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
panel <- read("panel")
age <- read("adjusted")
for (yr in unique(age$year)) {
  cut <- subset(panel, year==yr & age!="All")
  us <- subset(cut, area=="US")
  for (a in unique(age$area)) {
    st <- subset(cut, area==a)
    w <- as.numeric(us$original[match(st$age, us$age)])
    test <- weighted.mean(as.numeric(st$standard_pc), w)
    target <- age$adjusted_pc[age$area==a & age$year==yr]
    stopifnot(length(target)==1, abs(test-as.numeric(target))<0.0051)
  }
}
x <- read("exposure")
national <- subset(x,segment=="National")
for (key in c("discharges","medicare")) {
  values <- as.numeric(h[[key]])
  rate <- 100*sum(values[!is.na(h$stars)])/sum(values)
  expected <- if(key=="discharges") national$volume_pct else national$payment_pct
  stopifnot(abs(rate-as.numeric(expected))<0.00051)
}
ct <- subset(b, area=="CT")
print(tapply(as.numeric(ct$standard_pc),as.integer(ct$year)>=2020,mean))
stopifnot(all(diff(sort(as.integer(ct$year)))==1))
local <- subset(read("counties"), state=="CT" & year=="2024" & status=="Published")
for (i in c(0,1000,5000,10000,25000)) {
  values <- as.numeric(local$standard_pc[as.numeric(local$original)>=i])
  target <- subset(read("sensitivity"),state=="CT" & as.numeric(floor)==i)
  stopifnot(length(values)==as.numeric(target$included), abs(median(values)-as.numeric(target$median_pc))<1e-6)
}
