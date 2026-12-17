import cv2,numpy as np,sys
for f in sys.argv[1:]:
    im=cv2.imread(f)  # BGR
    b=im[:,:,0].astype(int)
    bad=((b<170)).astype(np.uint8)*255
    bad=cv2.dilate(bad,np.ones((3,3),np.uint8))
    print(f,'bad pixels',int((bad>0).sum()))
    out=cv2.inpaint(im,bad,3,cv2.INPAINT_TELEA)
    cv2.imwrite(f.replace('.png','_fix.png'),out)
