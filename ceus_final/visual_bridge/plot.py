from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).resolve().parent

def main():
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none','pdf.fonttype':42})
    d=pd.read_csv(P/'tables/bridge_stage_comparison.csv').set_index('background');inc=pd.read_csv(P/'tables/image_specific_increment.csv');inc=inc[(inc.group=='matched')&(inc.evaluation_support=='full')];s=pd.read_csv(P/'tables/actual_image_strategy_comparison.csv');s=s[(s.history=='H06')&(s.background=='roughness')&(s.evaluation_support=='full')]
    kinds=['source','amplitude','delay','roughness'];colors=['#7296b7','#c79374','#80aa9a','#a292b7'];fig,ax=plt.subplots(2,2,figsize=(10,7.4));x=np.arange(4)
    for j,(column,label,c) in enumerate([('legacy_sparse_actual_pct','Original sparse update','#c3c6c9'),('ensemble_operator_model_actual_pct','Operator-calibrated image update','#7296b7'),('noimage_pct','No measured-velocity control','#c79374')]):
        ax[0,0].bar(x+(j-1)*.24,d.loc[kinds,column],width=.22,label=label,color=c)
    ax[0,0].set(xticks=x,xticklabels=[k.title() for k in kinds],ylim=(-1.5,37),ylabel='EPE improvement over background (%)',title='a  Positive gain need not be image-specific');ax[0,0].axhline(0,color='.3',lw=.7);ax[0,0].legend(fontsize=7,frameon=False,loc='upper left')
    for i,(k,c) in enumerate(zip(kinds,colors)):
        v=inc[inc.background==k].image_excess_gain_pp.to_numpy();ax[0,1].bar(i,v.mean(),color=c,width=.55);ax[0,1].scatter(i+np.linspace(-.13,.13,len(v)),v,c='.25',s=13,zorder=3)
    ax[0,1].axhline(0,color='.3',lw=.7);ax[0,1].set(xticks=x,xticklabels=[k.title() for k in kinds],ylabel='Image minus no-velocity gain (percentage points)',title='b  Increment beyond the no-velocity control')
    lo=min(0,float((2*inc.increment_alignment).min()));hi=max(float((2*inc.increment_alignment).max()),float(inc.increment_energy.max()))*1.08
    ax[1,0].plot([lo,hi],[lo,hi],ls='--',lw=.8,c='.5',label='Zero MSE increment')
    for k,c in zip(kinds,colors):
        v=inc[inc.background==k];ax[1,0].scatter(2*v.increment_alignment,v.increment_energy,s=35,c=c,label=k.title(),edgecolors='white',linewidths=.5)
    ax[1,0].set(xlabel='Twice error–image-update alignment (m² s⁻²)',ylabel='Image-update energy (m² s⁻²)',title='c  Information helps below the diagonal');ax[1,0].legend(fontsize=7,frameon=False)
    for label,name,c,marker in [('image_O5','Actual rendered-image velocity','#7296b7','o'),('H04_operator_replay','H04 operator-error replay','#c79374','s')]:
        v=s[s.observation==label].sort_values('mobile_fraction');ax[1,1].plot(v.mobile_fraction,100*v.gain,label=name,c=c,marker=marker,lw=1.5)
    ax[1,1].axhline(0,color='.3',lw=.7);ax[1,1].set(xticks=[0,.5,1],xticklabels=['Fixed','Half / half','Mobile'],ylabel='EPE improvement over background (%)',title='d  H06 roughness: allocation ranking reverses');ax[1,1].legend(fontsize=7,frameon=False)
    fig.suptitle('Bridging conditional design benefits to actual image information',fontsize=13,y=.99)
    fig.text(.5,.015,'Retrospective numerical / rendered-image diagnostic • two hydraulic histories • no field-performance claim',ha='center',fontsize=8,color='.3')
    fig.tight_layout(rect=[0,.04,1,.96],h_pad=2.4,w_pad=2)
    for ext in ['svg','pdf','png']:fig.savefig(P/f'figures/visual_engineering_bridge.{ext}',dpi=220)
    plt.close(fig)
    pd.DataFrame([{'panel':'a','source':'tables/bridge_stage_comparison.csv'},{'panel':'b,c','source':'tables/image_specific_increment.csv','filter':'group=matched, support=full'},{'panel':'d','source':'tables/actual_image_strategy_comparison.csv','filter':'H06 roughness full'}]).to_csv(P/'figures/source_data_index.csv',index=False)

if __name__=='__main__':main()
