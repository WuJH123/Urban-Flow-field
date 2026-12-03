from .common import *
from shapely.geometry import box
from shapely.ops import unary_union

def prepare():
    tab=pd.read_csv(OUT/'tables/liege_instrument_summary.csv');base=unary_union([box(0,.6,3.36,.8),box(0,1.28,2.28,1.48),box(.6,0,.8,2.6),box(2.08,.6,2.28,2.6),box(.8,.8,2.08,1.28)])
    rows=[]
    for row in tab.to_dict('records'):
        name=row['layout'];holes=[]
        if name=='CO':holes=[box(.8,.8,2.08,1.28)]
        elif name!='CE':
            width=.227 if name=='Py5' else .36;by=.3 if name=='Py5' else .1;height=.09 if name in ['Px5','BU','BS','BD'] else .19
            xs=[.8+j*(width+by) for j in range(3)];ys=[.8,1.28-height]
            if name in ['BU','BS','BD']:
                ys=[.8,.995,1.19];xs=[.8,1.26] if name=='BU' else [1.26,1.72] if name=='BD' else [.8,1.72]
            holes=[box(x,y,x+width,y+height) for x in xs for y in ys]
        fluid=base.difference(unary_union(holes));poly=fluid if fluid.geom_type=='Polygon' else max(fluid.geoms,key=lambda x:x.area)
        rows.append(dict(layout=name,boundary=np.asarray(poly.exterior.coords)[:-1],holes=[np.asarray(h.coords)[:-1] for h in poly.interiors],inputs={k:row[k] for k in ['QA','QB','QC','h1','h2','h3']},reference={k:row[k] for k in ['hA','hB','hC','Q1','Q2','Q3']},source_Q_unit='m3/h',geometry_source='Li2022 Fig2/3/4 + ModelGeometry.h5',source_axis='file x right, y down in published plan; model coordinates retained',building_rounding_m=.001 if name=='Py5' else 0))
    dump(OUT/'configs/liege_model_inputs.json',dict(development_layout='CO',test_layouts=[r['layout'] for r in rows if r['layout']!='CO'],roughness_candidates=[.008,.012],mesh_dx_m=.08,finaltime_s=60,mean_interval_s=[50,60],initial_depth_m=.10,models=rows,inlet_operator_limitation='source water over first0.1m reach; inlet tanks and source momentum not explicitly reconstructed',surface_speed_validation='not equated with depth-average; h and Q only'))

def run():
    prepare();p=OUT/'experiments/hydrodynamics/liege';p.mkdir(exist_ok=True)
    with (OUT/'logs/liege_solver.log').open('w',encoding='utf8') as f:r=subprocess.run([str(ROOT/'.venv-hydro-v1/Scripts/python.exe'),str(OUT/'src/liege_worker.py'),str(OUT/'configs/liege_model_inputs.json'),str(p)],stdout=f,stderr=subprocess.STDOUT)
    if r.returncode:raise RuntimeError('Liège solver failed; see log')
    rows=[]
    for f in p.glob('*_dx0.08.npz'):
        z=load(f);name=str(z['layout']);n=float(z['roughness']);m=z['times']>=50;hmean=z['gauge_depth'][m].mean(0);qmean=z['outlet_Q'][m].mean(0);source=next(x for x in json.loads((OUT/'configs/liege_model_inputs.json').read_text(encoding='utf8'))['models'] if x['layout']==name)
        for k,pred in zip(['hA','hB','hC'],hmean):rows.append(dict(layout=name,roughness=n,quantity=k,predicted=pred,reference=source['reference'][k],absolute_error=abs(pred-source['reference'][k]),unit='m',split='development' if name=='CO' else 'layout_holdout',mass_residual_m3=np.max(abs(z['mass_residual'])),mesh_cells=len(z['xy'])))
        for k,pred in zip(['Q1','Q2','Q3'],qmean):ref=source['reference'][k]/3600;rows.append(dict(layout=name,roughness=n,quantity=k,predicted=pred,reference=ref,absolute_error=abs(pred-ref),unit='m3/s',split='development' if name=='CO' else 'layout_holdout',mass_residual_m3=np.max(abs(z['mass_residual'])),mesh_cells=len(z['xy'])))
    d=table(OUT/'tables/liege_model_metrics.csv',rows);dev=d[(d.layout=='CO')&(d.unit=='m')].groupby('roughness').absolute_error.mean();chosen=float(dev.idxmin());dump(OUT/'configs/liege_selected_roughness.json',dict(selected=chosen,selection_layout='CO',criterion='mean absolute inlet-depth error, no heldout layout used'))
    table(OUT/'tables/liege_selected_holdout_metrics.csv',d[d.roughness==chosen]);print('LIEGE_MODEL',len(d),'metrics',chosen,flush=True)
if __name__=='__main__':run()
