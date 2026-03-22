"""
evaluate.py — AeroVision 5-Class Evaluation
Classes: Building, Water, Barren, Forest, Agriculture
Usage: python evaluate.py
"""
import os, json
import numpy as np
import tensorflow as tf
from pathlib import Path
from datetime import datetime
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score

CFG = {
    "image_size":    128,
    "num_classes":   5,
    "batch_size":    4,
    "class_names":   ["Building", "Water", "Barren", "Forest", "Agriculture"],
    "class_colours": ["#e74c3c", "#2980b9", "#f1c40f", "#27ae60", "#a9dfbf"],
    "model_path":    r"D:\MajorProject\saved_model\best_model.h5",
    "data_raw_dir":  r"D:\MajorProject\DATASETS",
    "eval_out_dir":  r"D:\MajorProject\outputs\evaluation",
}
_REMAP = tf.constant([0,0,0,1,2,3,4], dtype=tf.int32)

def dice_loss(y_true, y_pred, smooth=1e-6):
    yt=tf.reshape(y_true,[-1]); yp=tf.reshape(y_pred,[-1])
    i=tf.reduce_sum(yt*yp)
    return 1.-(2.*i+smooth)/(tf.reduce_sum(yt)+tf.reduce_sum(yp)+smooth)

def combined_loss(y_true, y_pred):
    return tf.reduce_mean(tf.keras.losses.categorical_crossentropy(y_true,y_pred))+dice_loss(y_true,y_pred)

class MeanIoU(tf.keras.metrics.MeanIoU):
    def update_state(self,y_true,y_pred,sample_weight=None):
        return super().update_state(tf.argmax(y_true,axis=-1),tf.argmax(y_pred,axis=-1),sample_weight)

def load_image_mask(ip, mp):
    sz=CFG["image_size"]
    img=tf.io.read_file(ip); img=tf.image.decode_png(img,channels=3)
    img=tf.image.resize(img,[sz,sz]); img=tf.cast(img,tf.float32)/255.
    msk=tf.io.read_file(mp); msk=tf.image.decode_png(msk,channels=1)
    msk=tf.image.resize(msk,[sz,sz],method="nearest"); msk=tf.cast(msk,tf.int32)
    msk=tf.squeeze(msk,axis=-1); msk=tf.clip_by_value(msk,0,6); msk=tf.gather(_REMAP,msk)
    return img, tf.one_hot(msk,depth=CFG["num_classes"])

def collect_test_paths(root_dir):
    root=Path(root_dir)
    images=sorted((root/"Train").rglob("images_png/*.png"))+sorted((root/"Val").rglob("images_png/*.png"))
    masks=sorted((root/"Train").rglob("masks_png/*.png"))+sorted((root/"Val").rglob("masks_png/*.png"))
    if not images: raise FileNotFoundError(f"No images in {root_dir}")
    rng=np.random.default_rng(seed=42); idx=rng.permutation(len(images))
    n_test=int(len(idx)*0.15); test_idx=idx[-n_test:]
    imgs=np.array([str(p) for p in images]); msks=np.array([str(p) for p in masks])
    print(f"[Dataset] {len(images)} total pairs, using {n_test} for test.")
    return imgs[test_idx].tolist(), msks[test_idx].tolist()

def run_evaluation():
    print("="*60)
    print("  AeroVision — Model Evaluation (5-Class)")
    print(f"  Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*60)
    os.makedirs(CFG["eval_out_dir"], exist_ok=True)
    print(f"[Eval] Loading model: {CFG['model_path']}")
    model=tf.keras.models.load_model(CFG["model_path"],
        custom_objects={"combined_loss":combined_loss,"MeanIoU":MeanIoU})
    ip,mp=collect_test_paths(CFG["data_raw_dir"])
    ds=tf.data.Dataset.from_tensor_slices((ip,mp))
    ds=ds.map(load_image_mask,num_parallel_calls=tf.data.AUTOTUNE)
    ds=ds.batch(CFG["batch_size"]).prefetch(tf.data.AUTOTUNE)
    print("[Eval] Running inference ...")
    all_true,all_pred=[],[]
    for imgs,msks in ds:
        preds=model.predict(imgs,verbose=0)
        all_true.append(tf.argmax(msks,axis=-1).numpy().flatten())
        all_pred.append(tf.argmax(preds,axis=-1).numpy().flatten())
    y_true=np.concatenate(all_true); y_pred=np.concatenate(all_pred)
    nc=CFG["num_classes"]; names=CFG["class_names"]
    pixel_acc=np.mean(y_true==y_pred)
    iou=[( np.sum((y_true==c)&(y_pred==c)) / (np.sum((y_true==c)|(y_pred==c))+1e-6) ) for c in range(nc)]
    miou=np.mean(iou)
    acc_pc=[np.mean(y_pred[y_true==c]==c) if np.sum(y_true==c)>0 else 0. for c in range(nc)]
    prec=precision_score(y_true,y_pred,average=None,labels=list(range(nc)),zero_division=0)
    rec=recall_score(y_true,y_pred,average=None,labels=list(range(nc)),zero_division=0)
    f1=f1_score(y_true,y_pred,average=None,labels=list(range(nc)),zero_division=0)
    print(f"\n{'-'*50}")
    print(f"  Overall Pixel Accuracy : {pixel_acc:.4f}")
    print(f"  Mean IoU (mIoU)        : {miou:.4f}")
    print(f"{'-'*50}")
    print(f"\n  {'Class':<15} {'Acc':>6} {'Prec':>6} {'Rec':>6} {'F1':>6} {'IoU':>6}")
    print("  "+"-"*45)
    for i,n in enumerate(names):
        print(f"  {n:<15} {acc_pc[i]:>6.3f} {prec[i]:>6.3f} {rec[i]:>6.3f} {f1[i]:>6.3f} {iou[i]:>6.3f}")
    print()
    if miou>=0.40: print(f"  ✅ Criterion MET: mIoU={miou:.4f} >= 0.40")
    elif miou>=0.20: print(f"  ⚠️  Acceptable for CPU: mIoU={miou:.4f}")
    else: print(f"  ❌ Criterion NOT met: mIoU={miou:.4f} < 0.40")
    cm=confusion_matrix(y_true,y_pred,labels=list(range(nc)))
    fig,ax=plt.subplots(figsize=(7,6))
    im=ax.imshow(cm,interpolation="nearest",cmap="Blues"); plt.colorbar(im,ax=ax)
    ax.set_xticks(range(nc)); ax.set_xticklabels(names,rotation=45,ha="right",fontsize=9)
    ax.set_yticks(range(nc)); ax.set_yticklabels(names,fontsize=9)
    ax.set_xlabel("Predicted"); ax.set_ylabel("True"); ax.set_title("Confusion Matrix — 5-Class")
    for i in range(nc):
        for j in range(nc):
            ax.text(j,i,str(cm[i,j]),ha="center",va="center",fontsize=8,
                    color="white" if cm[i,j]>cm.max()/2 else "black")
    plt.tight_layout()
    cp=os.path.join(CFG["eval_out_dir"],"confusion_matrix.png")
    plt.savefig(cp,dpi=150); plt.close(); print(f"[Eval] Confusion matrix saved: {cp}")
    fig,axes=plt.subplots(1,2,figsize=(12,5)); cols=CFG["class_colours"]
    axes[0].bar(names,iou,color=cols); axes[0].set_title("IoU per Class"); axes[0].set_ylim(0,1)
    axes[0].axhline(miou,color="red",linestyle="--",label=f"mIoU={miou:.3f}"); axes[0].legend()
    axes[0].tick_params(axis="x",rotation=30)
    axes[1].bar(names,f1,color=cols); axes[1].set_title("F1 per Class"); axes[1].set_ylim(0,1)
    axes[1].tick_params(axis="x",rotation=30)
    plt.tight_layout()
    mp2=os.path.join(CFG["eval_out_dir"],"per_class_metrics.png")
    plt.savefig(mp2,dpi=150); plt.close(); print(f"[Eval] Metrics chart saved: {mp2}")
    summary={"pixel_accuracy":float(pixel_acc),"mean_iou":float(miou),
             "per_class":{names[i]:{"accuracy":float(acc_pc[i]),"precision":float(prec[i]),
             "recall":float(rec[i]),"f1":float(f1[i]),"iou":float(iou[i])} for i in range(nc)}}
    sp=os.path.join(CFG["eval_out_dir"],"evaluation_summary.json")
    with open(sp,"w") as f: json.dump(summary,f,indent=2)
    print(f"[Eval] Summary saved: {sp}")
    print("[Eval] ✅ Evaluation complete.")

if __name__=="__main__":
    run_evaluation()
