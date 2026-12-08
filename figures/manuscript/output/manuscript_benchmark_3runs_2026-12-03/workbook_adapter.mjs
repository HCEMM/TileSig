import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {FileBlob, SpreadsheetFile} from '@oai/artifact-tool';

const here=path.dirname(fileURLToPath(import.meta.url));
const verifyOnly=process.argv[2]==='--verify';
const source=verifyOnly?path.resolve(process.argv[3]):path.join(here,'source_backup/TileSig_Benchmark_Tables.xlsx');
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(source));
await fs.mkdir(path.join(here,'qa'),{recursive:true});
const patchPath=verifyOnly?null:process.argv[2];
if(patchPath){
  const patch=JSON.parse(await fs.readFile(patchPath,'utf8'));
  for(const [sheetName,cells] of Object.entries(patch.sheets)){
    const sheet=wb.worksheets.getItem(sheetName);
    for(const [address,change] of Object.entries(cells)){
      const cell=sheet.getRange(address);
      if('formula' in change)cell.formulas=[[change.formula]];
      else cell.values=[[change.value]];
      if('bold' in change)cell.format.font.bold=change.bold;
      if('number_format' in change)cell.setNumberFormat(change.number_format);
    }
  }
}
wb.recalculate();
for(const name of ['Table 1','Table S1']){
 const image=await wb.render({sheetName:name,range:name==='Table 1'?'B2:H17':'B2:H20',scale:1.5,format:'png'});
 await fs.writeFile(path.join(here,'qa',`${verifyOnly?'verified':patchPath?'updated':'source'}_${name.replaceAll(' ','_')}.png`),new Uint8Array(await image.arrayBuffer()));
}
const inspection=await wb.inspect({kind:'table',range:'Table 1!B6:H13',include:'values,formulas',tableMaxRows:8,tableMaxCols:7,maxChars:4000});
await fs.writeFile(path.join(here,'qa','workbook_inspection.ndjson'),inspection.ndjson);
const errors=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:100},summary:'formula error scan',maxChars:3000});
await fs.writeFile(path.join(here,'qa','workbook_error_scan.ndjson'),errors.ndjson);
if(!verifyOnly){
 const output=await SpreadsheetFile.exportXlsx(wb);
 await output.save(path.join(here,'qa',patchPath?'workbook_artifact_candidate.xlsx':'workbook_import_roundtrip.xlsx'));
}
console.log(JSON.stringify({status:'exported',mode:patchPath?'updated':'baseline',source}));
