let
 Source = Csv.Document(Web.Contents("https://yuqi-han.github.io/cms-medicare-healthcare-analytics/bi.csv"),[Delimiter=",",Encoding=65001]),
 Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
 Typed = Table.TransformColumnTypes(Headers,List.Transform(Table.ColumnNames(Headers),each {_,if List.Contains({"area","age"},_) then type text else if _="year" then Int64.Type else type number}),"en-US")
in
 Typed
