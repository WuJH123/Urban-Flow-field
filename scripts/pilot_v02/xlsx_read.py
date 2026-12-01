"""Read cached cell values from source XLSX without changing source spreadsheets."""
import zipfile,xml.etree.ElementTree as ET,re

def sheets(path):
 ns={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'};result={}
 with zipfile.ZipFile(path) as z:
  strings=[''.join(t.itertext()) for t in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('m:si',ns)] if 'xl/sharedStrings.xml' in z.namelist() else []
  for name in sorted(n for n in z.namelist() if re.match(r'xl/worksheets/sheet\d+\.xml$',n)):
   rows=[]
   for row in ET.fromstring(z.read(name)).findall('.//m:sheetData/m:row',ns):
    cells={}
    for c in row.findall('m:c',ns):
     v=c.find('m:v',ns);t=c.get('t');value=v.text if v is not None else None
     if t=='s' and value is not None:value=strings[int(value)]
     elif t=='inlineStr':value=''.join(c.find('m:is',ns).itertext())
     elif value is not None:
      try:value=float(value)
      except ValueError:pass
     if value is not None:cells[c.get('r')]=value
    if cells:rows.append(cells)
   result[name]=rows
 return result

if __name__=='__main__':
 from .common import *
 root=OUT/'sources/liege/LSPIV_VideoData_BU/LSPIV_VideoData_BU/P1/P1_A1'
 for p in root.glob('*.xlsx'):dump(OUT/'references/liege'/(p.stem+'.json'),sheets(p))
