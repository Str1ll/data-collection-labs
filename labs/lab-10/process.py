import gzip
import json
import time
import zipfile
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

SOURCE = Path('digtrace_2018_2022.csv.zip')
OUT = Path('results')
OUT.mkdir(exist_ok=True)
missing = Counter()
years = Counter()
groups = Counter()
bins = Counter()
marks = Counter()
checks = Counter()
samples = {k: [] for k in ('date', 'max_nonpositive', 'grade_negative', 'grade_above_max', 'journal_difference')}
hashes, idhashes = [], []
rows = 0
start = time.time()

with zipfile.ZipFile(SOURCE) as archive:
    csvs = [n for n in archive.namelist() if n.endswith('.csv') and not n.startswith('__MACOSX/')]
    assert len(csvs) == 1, f'Ожидался один CSV, найдено: {csvs}'
    with archive.open(csvs[0]) as source, gzip.open(OUT / 'prepared_events.csv.gz', 'wt', encoding='utf-8', newline='', compresslevel=3) as destination:
        for chunk in pd.read_csv(source, chunksize=100_000, dtype=str, keep_default_na=False, encoding='utf-8-sig'):
            n = len(chunk)
            rows += n
            chunk = chunk.replace('', np.nan)
            if rows == n:
                columns = chunk.columns.tolist()
                (OUT / 'columns.json').write_text(json.dumps(columns, ensure_ascii=False), encoding='utf-8')
            for col, count in chunk.isna().sum().items():
                missing[col] += int(count)
            hashes.append(pd.util.hash_pandas_object(chunk, index=False).to_numpy())
            idhashes.append(pd.util.hash_pandas_object(chunk['Id'], index=False).to_numpy())
            grade = pd.to_numeric(chunk['Grade'], errors='coerce')
            maximum = pd.to_numeric(chunk['GradeMax'], errors='coerce')
            valid_max = maximum.notna() & maximum.gt(0)
            valid_grade = grade.notna() & valid_max & grade.ge(0) & grade.le(maximum)
            zero_date = chunk['Date'].fillna('').str.startswith('01.01.0001')
            date = pd.to_datetime(chunk['Date'].where(~zero_date), format='%d.%m.%Y %H:%M:%S', errors='coerce')
            numeric = grade.notna() & maximum.notna()
            masks = {'date':zero_date, 'max_nonpositive':maximum.notna() & maximum.le(0), 'grade_negative':grade.notna() & grade.lt(0), 'grade_above_max':numeric & valid_max & grade.gt(maximum), 'journal_difference':chunk['JournalId'].notna() & chunk['Id_journal'].notna() & chunk['JournalId'].ne(chunk['Id_journal'])}
            for name, mask in masks.items():
                checks[name] += int(mask.sum())
                if len(samples[name]) < 3:
                    cols = {'date':['Date','Year'], 'max_nonpositive':['Grade','GradeMax','GradeType'], 'grade_negative':['Grade','GradeMax','GradeType'], 'grade_above_max':['Grade','GradeMax','GradeType'], 'journal_difference':['Year','Term']}[name]
                    samples[name].extend(chunk.loc[mask, cols].head(3-len(samples[name])).fillna('<пусто>').to_dict('records'))
            checks['date_invalid_or_missing'] += int(date.isna().sum())
            checks['valid_grade'] += int(valid_grade.sum())
            checks['year_requested_mismatch'] += int((chunk['Year'].notna() & chunk['RequestedYear'].notna() & chunk['Year'].ne(chunk['RequestedYear'])).sum())
            ratio = (grade / maximum).where(valid_grade)
            chunk['Date_parsed'] = date.dt.strftime('%Y-%m-%dT%H:%M:%S')
            chunk['Date_unusable'] = date.isna().astype('int8')
            chunk['Grade_valid'] = valid_grade.astype('int8')
            chunk['Grade_fraction'] = ratio.round(6)
            y = chunk['Year'].fillna('<пусто>')
            for year, count in y.value_counts().items(): years[year] += int(count)
            score_bin = pd.cut(ratio, bins=[-0.000001, .2, .4, .6, .8, 1], labels=['0–20%', '20–40%', '40–60%', '60–80%', '80–100%'], include_lowest=True)
            for key, count in pd.DataFrame({'Year':y, 'bin':score_bin}).groupby(['Year','bin'], observed=True).size().items(): bins[key] += int(count)
            for key, count in pd.DataFrame({'Year':y, 'Mark':chunk['Mark'].fillna('<пусто>')}).groupby(['Year','Mark']).size().items(): marks[key] += int(count)
            tmp = pd.DataFrame({'Year':y, 'Term':chunk['Term'].fillna('<пусто>'), 'GradeType':chunk['GradeType'].fillna('<пусто>'), 'fraction':ratio, 'unusable':date.isna().astype(int), 'missing_event_type':chunk['EventType'].isna().astype(int)})
            stats = tmp.groupby(['Year','Term','GradeType'], dropna=False).agg(n=('fraction','size'), valid=('fraction','count'), score_sum=('fraction','sum'), missing_date=('unusable','sum'), missing_type=('missing_event_type','sum'))
            for key, vals in stats.iterrows():
                for col in stats.columns: groups[(*key,col)] += float(vals[col])
            chunk.to_csv(destination, index=False, header=(rows == n), na_rep='')
            print('Строк обработано:', rows, 'сек:',round(time.time()-start,1),flush=True)

all_hash = np.concatenate(hashes); all_id = np.concatenate(idhashes)
checks['duplicate_row_hashes'] = int(len(all_hash)-np.unique(all_hash).size)
checks['duplicate_id_hashes'] = int(len(all_id)-np.unique(all_id).size)
g = {}
for (year,term,typ,col),v in groups.items(): g.setdefault((year,term,typ),{})[col]=v
group_df=pd.DataFrame([{'Year':k[0],'Term':k[1],'GradeType':k[2],**v} for k,v in g.items()])
group_df.to_csv(OUT/'year_term_type.csv',index=False)
pd.DataFrame([{'Year':k[0],'interval':k[1],'count':v} for k,v in bins.items()]).to_csv(OUT/'grade_distribution.csv',index=False)
pd.DataFrame([{'Year':k[0],'Mark':k[1],'count':v} for k,v in marks.items()]).to_csv(OUT/'mark_distribution.csv',index=False)
pd.DataFrame([{'column':c,'missing':missing[c],'share':missing[c]/rows} for c in columns]).to_csv(OUT/'missing.csv',index=False)
summary={'rows':rows,'columns':len(columns),'years':dict(years),'checks':dict(checks),'examples':samples,'elapsed_seconds':round(time.time()-start,1),'duplicate_method':'64-bit hash; collisions theoretically possible'}
(OUT/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(summary,ensure_ascii=False,indent=2))
