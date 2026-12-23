import sys;from synth import *;import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
st=sys.argv[1];a,b=map(float,sys.argv[2:4]);x=np.load(HERE+f'/../build/stems/{st}.npy')[int(a*FS):int(b*FS)]
f,ax=plt.subplots(2,1,figsize=(15,8));ax[0].plot(np.arange(len(x))/FS+a,x,lw=.4);ax[1].specgram(x+1e-9,NFFT=2048,Fs=FS,noverlap=1536,cmap='magma',vmin=-140,vmax=-30 if st not in('pf','mb','be') else -90);ax[1].set_ylim(0,9000);plt.tight_layout();plt.savefig(sys.argv[4],dpi=70)
