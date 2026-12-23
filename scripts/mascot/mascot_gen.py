"""Mascot dê thẩm phán, bản 2 (vẽ theo ảnh mẫu, toạ độ = pixel của ảnh 1024x1024).
Chạy: python3 mascot_gen.py  ->  mascot.svg, mascot-mark.svg, favicon.svg, mascot-{idle,thinking,answer,hello,wave}.json
Chạy: python3 mascot_gen.py --icon  ->  thêm favicon.ico, apple-icon.png (cần pip install cairosvg pillow).
Sửa hình ở đây rồi sinh lại, đừng sửa tay file JSON. Trong L: lớp đứng trước nằm trên; trong mỗi lớp: hình đứng trước nằm trên."""
import json,re,math,sys
FUR,FURS,WH,WHS='#F6E9D3','#E6CFAE','#FFFCF6','#EADCC8'
LN,PK,PKD='#73492F','#F2A79B','#E58A80'
HN,HNL,HND='#B58352','#CDA06C','#8E6239'
RB,RBD,RBL,RLN='#383C57','#2A2D43','#474C6B','#1D1F30'
GO,GOL,GOD='#EBB04A','#FFDC83','#B97F24'
WD,WDL,WDD,WLN='#91502F','#B87348','#6F3820','#4A2415'
TB,TBL,TBD='#B9753F','#CC8B52','#9A5B30'
HF,HFL='#5F4B3F','#7D6656'
EYE,EYEB='#33201A','#7E4A31'
CX=536                                   # trục đối xứng của đầu
X0,Y0,W,H=-14,10,1008,976                # khung nhìn (tỉ lệ 252:244)
OL=9
TOK=r'[MCLZ]|-?[\d.]+'
def E(x,y,rx,ry,fill,op=100,stroke=None,w=0): return dict(k='e',x=x,y=y,rx=rx,ry=ry,fill=fill,op=op,stroke=stroke,w=w)
def P(d,fill=None,stroke=None,w=0,op=100): return dict(k='p',d=d,fill=fill,stroke=stroke,w=w,op=op)
def ln(d,c=LN,w=6): return P(d,None,c,w)
def O(d,fill,*inner,c=LN,w=OL): return [ln(d,c,w),*inner,P(d,fill)]      # viền trên cùng, mảng bóng ở giữa, nền dưới
def tf(d,f):
    o=[];b=[]
    for t in re.findall(TOK,d):
        if t in 'MCLZ': o.append(t);continue
        b.append(float(t))
        if len(b)==2: o+=[f'{v:.1f}' for v in f(*b)];b=[]
    return ' '.join(o)
mir=lambda d:tf(d,lambda x,y:(2*CX-x,y))
def mm(s):
    if isinstance(s,list): return [mm(i) for i in s]
    return {**s,'x':2*CX-s['x']} if s['k']=='e' else {**s,'d':mir(s['d'])}
def sym(d):
    """nửa trái (từ điểm giữa trên tới điểm giữa dưới, M + C) -> hình kín đối xứng"""
    n=[float(x) for x in re.findall(r'-?[\d.]+',d)];p=[(n[i],n[i+1]) for i in range(0,len(n),2)]
    q=[(2*CX-x,y) for x,y in p[::-1]][1:]
    return d+' '+' '.join('C '+' '.join(f'{a:g} {b:g}' for a,b in q[i:i+3]) for i in range(0,len(q),3))+' Z'
def turn(d,a,c,t=(0,0)):
    q=math.radians(a);co,si=math.cos(q),math.sin(q)
    return tf(d,lambda x,y:(c[0]+(x+t[0]-c[0])*co-(y+t[1]-c[1])*si,c[1]+(x+t[0]-c[0])*si+(y+t[1]-c[1])*co))
def star4(x,y,r):
    k=r*.16
    return f'M {x} {y-r} C {x+k} {y-k*1.6} {x+k*1.6} {y-k} {x+r*.82} {y} C {x+k*1.6} {y+k} {x+k} {y+k*1.6} {x} {y+r} C {x-k} {y+k*1.6} {x-k*1.6} {y+k} {x-r*.82} {y} C {x-k*1.6} {y-k} {x-k} {y-k*1.6} {x} {y-r} Z'
def rr(x0,y0,x1,y1,r):
    k=r*.45
    return f'M {x0+r} {y0} L {x1-r} {y0} C {x1-k} {y0} {x1} {y0+k} {x1} {y0+r} L {x1} {y1-r} C {x1} {y1-k} {x1-k} {y1} {x1-r} {y1} L {x0+r} {y1} C {x0+k} {y1} {x0} {y1-k} {x0} {y1-r} L {x0} {y0+r} C {x0} {y0+k} {x0+k} {y0} {x0+r} {y0} Z'
# ---- hình đầu
HEAD_=sym('M536 236 C490 236 440 246 408 268 C368 295 346 340 345 395 C344 440 342 472 327 512 C334 518 340 520 346 519 C338 532 333 543 331 557 C339 559 346 558 353 555 C350 566 350 574 352 585 C362 585 370 583 377 579 C410 620 470 640 536 640')
BLAZE=sym('M536 244 C500 244 468 256 452 284 C474 326 494 362 494 412 C494 462 470 500 452 534 C440 566 450 602 484 620 C500 630 520 635 536 635')
JAW='M347 470 C346 500 338 520 337 548 C346 556 356 566 357 578 C366 580 374 576 380 574 C402 604 436 622 480 632 C420 596 372 556 347 470 Z'
HORN='M388 292 C388 232 372 182 325 153 C306 143 285 147 274 139 C266 128 284 116 315 111 C400 103 466 150 486 236 L484 268 Z'
HORNS='M391 288 C390 230 374 182 329 154 C366 162 414 200 420 280 Z'
HORNH='M330 117 C396 116 444 150 464 214 C436 164 394 134 330 129 Z'
RIDG='M342 111 C339 125 332 140 323 152 M387 119 C374 134 358 151 348 168 M428 144 C409 155 385 172 369 192 M459 181 C434 186 403 200 383 221 M478 219 C448 220 413 232 390 252'
EAR='M374 311 C322 309 270 341 232 361 C202 374 179 375 184 393 C190 422 221 447 265 448 C306 448 332 436 352 422 L356 330 Z'
EARI='M347 382 C300 379 258 392 206 388 C201 396 210 414 234 425 C270 438 316 430 347 411 Z'
EARS='M190 398 C200 424 228 441 265 442 C304 442 330 432 348 420 L348 408 C312 432 262 436 226 420 C208 410 202 400 200 390 Z'
TUFT='M452 256 C468 235 490 226 513 230 C499 214 506 199 523 200 C553 202 575 218 575 246 C590 236 605 240 613 253 C601 256 596 262 594 271 C597 297 580 319 556 318 C560 327 549 343 519 345 C501 342 490 331 494 318 C474 322 452 308 456 288 C465 286 470 280 470 273 C462 270 455 264 452 256 Z'
BEARD='M487 634 C484 648 487 662 492 673 C498 671 501 668 504 663 C507 681 515 691 527 698 C535 692 540 684 543 676 C548 680 552 681 557 681 C572 668 584 652 585 634'
NOSE=sym('M536 507 C519 504 502 506 502 517 C502 530 520 538 536 538')
HEADSH=[*O(HEAD_,FUR,P(BLAZE,WH),P(JAW,FURS),P(mir(JAW),FURS))]
SMILE='M466 545 C474 573 512 578 536 561 C560 578 598 573 606 545 M460 549 C463 546 467 544 472 543 M612 549 C609 546 605 544 600 543'
MOUTH='M498 571 C505 593 520 604 536 604 C552 604 567 593 574 571 C560 574 546 570 536 562 C526 570 512 574 498 571 Z'
FACE=[*O(NOSE,PKD,P('M512 514 C520 510 540 509 552 511 C545 517 524 519 512 514 Z',PK),w=6),ln('M536 538 L536 561',w=7),ln(SMILE,w=7),
      ln(MOUTH,w=6),P('M507 589 C520 577 552 577 565 589 C557 598 547 602 536 602 C525 602 515 598 507 589 Z',PK),P(MOUTH,'#8C3B34'),
      *[E(x,516,rx,ry,PKD,op) for x in(397,675) for rx,ry,op in((14,8,18),(22,13,18),(29,17,18),(35,21,18))]]
SCL=lambda s:[ln('M388 456 C384 416 404 400 430 400 C457 400 470 420 468 456' if s<0 else mir('M388 456 C384 416 404 400 430 400 C457 400 470 420 468 456'),EYE,9),
              ln('M396 487 C408 492 420 493 432 492' if s<0 else mir('M396 487 C408 492 420 493 432 492'),LN,5)]
SHUT='M389 467 C404 483 456 483 471 467'
JOY='M390 470 C400 424 458 424 469 470'
PUP=lambda x:[E(x-10,436,12,12,WH),E(x+10,446,5.5,5.5,WH),E(x+2,474,17,11,EYEB),E(x,451,31,39,EYE)]
# ---- búa (hệ riêng: tay cầm ở 0,0, cán dựng đứng) rồi xoay về tư thế giơ
HAND=(265,735);TILT=-24
def G(l): return [{**s,'d':turn(s['d'],TILT,HAND,HAND)} for s in l]
wood=lambda d,*i:O(d,WD,*i,c=WLN,w=8)
GAVEL=G([*wood(rr(-90,-202,-56,-98,16),P(rr(-84,-192,-62,-170,9),WDL)),*wood(rr(56,-202,90,-98,16),P(rr(62,-192,84,-170,9),WDL)),
  *wood(rr(-58,-192,-34,-108,8),P(rr(-52,-184,-38,-168,6),WDL)),*wood(rr(34,-192,58,-108,8),P(rr(38,-184,52,-168,6),WDL)),
  *O(rr(-36,-190,36,-110,5),GO,P('M-32 -178 L32 -178 L32 -160 L-32 -160 Z',GOL),P('M-32 -126 L32 -126 L32 -113 L-32 -113 Z',GOD),c=WLN,w=8),
  *wood(rr(-19,-112,19,-92,8)),*wood('M-10 -92 C-8 -50 -13 0 -13 62 C-13 78 13 78 13 62 C13 0 8 -50 10 -92 Z',P('M-6 -86 L-1 -86 L-3 56 L-8 56 Z',WDL))])
hoof=lambda d,*i:O(d,HF,*i,c='#33261F',w=7)
FING=[*hoof('M222 712 C224 698 244 694 258 702 C268 710 266 726 256 732 C242 738 220 732 222 712 Z',P('M232 710 C238 703 248 703 254 708 C247 709 239 711 232 716 Z',HFL)),
      *hoof('M228 748 C230 734 250 732 264 738 C276 746 272 762 262 767 C246 772 228 766 228 748 Z',P('M238 746 C244 740 254 740 260 744 C253 745 245 747 238 752 Z',HFL)),
      *hoof('M264 694 C268 681 284 680 291 690 C298 702 294 720 284 725 C272 728 260 710 264 694 Z',P('M271 696 C274 689 281 688 285 693 C280 695 275 699 272 704 Z',HFL))]
SHO=(425,690)
SLV='M426 652 C396 662 356 694 310 706 C320 746 324 790 314 838 C322 852 342 862 358 859 C386 846 398 800 402 746 C424 734 440 700 434 668 C433 660 431 654 426 652 Z'
DRAPE='M318 776 L259 781 C255 814 267 842 290 851 C310 858 334 862 350 859 Z'
ARMR='M650 653 C704 664 730 706 751 750 C773 792 796 830 789 864 C782 897 750 920 715 916 C688 906 652 870 630 836 C640 819 666 802 690 795 C668 768 650 736 644 700 C642 680 643 662 650 653 Z'
UPW='M650 653 C700 660 762 690 812 726 C846 750 850 800 812 814 C770 826 700 800 646 780 C642 740 642 690 650 653 Z'
FORE='M764 762 C772 715 790 670 806 634 L886 664 C880 712 866 770 852 794 C836 824 790 826 772 806 C762 794 762 776 764 762 Z'
BODY=sym('M536 636 C490 634 440 632 418 652 C390 676 384 760 386 882 C430 882 480 882 536 882')
JAB='M500 676 C488 716 475 758 470 791 C486 801 505 809 527 811 C550 810 567 803 583 794 C578 752 572 712 564 676 Z'
SHLD='M616 709 C625 716 634 718 644 718 C646 745 641 763 616 776 C591 763 586 745 588 718 C598 718 607 716 616 709 Z'
DESK='M92 872 L886 872 C896 872 901 876 906 882 L960 948 L20 948 L74 882 C79 876 83 872 92 872 Z'
BX=148
tier=lambda x,y,rx,ry,h:f'M {x-rx} {y} C {x-rx} {y-ry*1.33:.1f} {x+rx} {y-ry*1.33:.1f} {x+rx} {y} L {x+rx} {y+h} C {x+rx} {y+h+ry*1.33:.1f} {x-rx} {y+h+ry*1.33:.1f} {x-rx} {y+h} Z'
BULB='M536 48 C574 48 598 76 598 108 C598 136 576 146 567 170 L505 170 C496 146 474 136 474 108 C474 76 498 48 536 48 Z'
cloud='M70 74 C92 38 146 34 170 66 C210 62 230 106 208 138 C210 178 164 196 134 180 C102 202 54 188 50 156 C22 128 32 78 70 74 Z'
sp=lambda x,y,r:P(star4(x,y,r),GO)
L=[
 ('rays','head',(536,110),[ln('M536 28 L536 14 M483 42 L475 30 M589 42 L597 30 M452 72 L440 65 M620 72 L632 65',GO,9)]),
 ('bulb','head',(536,205),[ln('M494 104 C494 86 506 72 522 67',WH,9),ln('M520 168 L516 128 L536 142 L556 128 L552 168',GOD,6),*O(rr(508,170,564,206,12),'#C9CEDB',ln('M512 187 L560 187',LN,5)),*O(BULB,'#FFD65C')]),
 ('dot1',None,(92,116),[E(92,116,11,11,LN)]),('dot2',None,(126,116),[E(126,116,11,11,LN)]),('dot3',None,(160,116),[E(160,116,11,11,LN)]),
 ('bubble',None,(126,116),O(cloud,'#FFFFFF')),
 ('puff',None,(225,230),[E(214,216,15,14,'#FFFFFF',stroke=LN,w=OL),E(246,254,9,8.5,'#FFFFFF',stroke=LN,w=8)]),
 ('hit',None,(BX,868),[sp(30,770,30),sp(234,704,20),sp(20,850,16),ln('M52 836 L30 822 M240 836 L262 820',GO,10)]),
 ('shutL','head',(430,474),[ln(SHUT,EYE,10)]),('shutR','head',(642,474),[ln(mir(SHUT),EYE,10)]),
 ('joyL','head',(430,450),[ln(JOY,EYE,11)]),('joyR','head',(642,450),[ln(mir(JOY),EYE,11)]),
 ('lidL','blL',(430,450),SCL(-1)),('lidR','blR',(642,450),SCL(1)),
 ('pupL','blL',(436,451),PUP(436)),('pupR','blR',(636,451),PUP(636)),
 ('sclL','blL',(430,450),[E(429,449,41,45,'#FFFFFF')]),('sclR','blR',(642,450),[E(643,449,41,45,'#FFFFFF')]),
 ('brows','head',(536,362),[ln('M395 372 C407 355 427 350 442 358',"#8D6348",12),ln(mir('M395 372 C407 355 427 350 442 358'),"#8D6348",12)]),
 ('face','head',(536,540),FACE),
 ('tuft','head',(530,250),O(TUFT,WH,ln('M486 262 C475 280 480 302 494 314 M524 276 C516 296 508 308 495 317 M546 268 C562 280 566 302 556 316 M575 246 C574 254 571 260 566 265',w=5),P('M520 340 C546 338 556 326 554 316 C574 314 590 298 590 274 C578 300 556 306 540 312 C534 326 520 332 500 330 C506 337 512 340 520 340 Z',WHS))),
 ('beard','head',(536,622),[ln(BEARD,w=OL),ln('M512 640 C512 652 514 660 518 668 M552 642 C553 652 551 660 547 668',WHS,6),P(BEARD,WH)]),
 ('headshape','head',(536,440),HEADSH),
 ('hornL','head',(430,280),O(HORN,HN,ln(RIDG,HND,6),P(HORNS,HND,op=55),P(HORNH,HNL))),
 ('hornR','head',(642,280),mm(O(HORN,HN,ln(RIDG,HND,6),P(HORNS,HND,op=55),P(HORNH,HNL)))),
 ('earL','head',(356,372),O(EAR,FUR,P(EARI,PK),P(EARS,FURS))),
 ('earR','head',(716,372),mm(O(EAR,FUR,P(EARI,PK),P(EARS,FURS)))),
 ('foreW','armW',(806,768),[*hoof('M836 590 C826 562 834 528 855 522 C867 520 874 530 876 541 C884 528 899 528 905 543 C913 566 905 596 894 607 C874 614 848 606 836 590 Z',ln('M876 541 C875 556 872 568 867 577','#33261F',6),P('M842 556 C843 542 850 532 858 531 C852 542 849 552 848 564 Z',HFL)),
   ln(FORE,RLN),ln('M796 664 L875 693',GO,11),ln('M780 742 C790 736 800 734 810 736',RLN,5),P('M868 668 L886 666 C880 712 866 770 852 794 C838 818 812 822 792 816 C840 800 862 730 868 668 Z',RBD),P(FORE,RB),
   *O('M812 646 C820 616 830 598 842 586 L897 604 C893 632 887 652 881 668 Z',FUR)]),
 ('armW','body',(664,700),[ln(UPW,RLN),P('M660 776 C710 800 770 822 812 814 C846 802 846 768 832 748 C828 786 770 796 660 776 Z',RBD),P(UPW,RB)]),
 ('grip','armN',HAND,[*FING,*GAVEL]),
 ('sleeve','armN',SHO,[ln(SLV,RLN),ln('M341 700 C350 744 354 800 343 852',GO,11),ln('M412 700 C396 716 384 728 372 736 M396 760 C388 762 380 762 372 760',RLN,5),P('M398 748 C392 800 380 840 358 855 C350 858 340 856 332 852 C362 836 372 790 374 752 Z',RBD),P(SLV,RB)]),
 ('wrist','armN',SHO,[*O('M300 688 C318 720 326 760 320 800 L278 792 C262 770 262 716 282 692 Z',FUR),*O(DRAPE,RBD,c=RLN)]),
 ('hand2','body',(640,880),[*hoof('M622 852 C600 849 575 866 573 888 C572 901 584 909 599 909 C614 916 641 915 651 905 C660 880 642 855 622 852 Z',ln('M606 906 C600 892 602 878 610 868','#33261F',6),P('M588 880 C592 868 604 860 614 860 C604 868 596 878 592 890 Z',HFL)),
   ln(ARMR,RLN),ln('M651 821 C684 838 724 872 744 906',GO,11),ln('M690 795 C706 790 722 790 736 796 M694 778 C704 768 716 764 728 764',RLN,5),P('M784 850 C784 890 750 912 718 911 C706 906 694 898 684 888 C730 892 768 880 784 850 Z',RBD),P(ARMR,RB),
   *O('M640 838 C626 844 612 850 606 860 L640 906 C664 904 690 898 702 890 Z',FUR)]),
 ('block',None,(BX,922),[E(BX,867,58,8,WDL),*O(tier(BX,868,74,15,12),WD,c=WLN,w=8),*O(tier(BX,888,90,17,14),WDD,c=WLN,w=8)]),
 ('desk',None,(490,950),[*O(rr(16,946,964,982,11),TBD,P('M24 951 L956 951 L956 959 L24 959 Z',TB),c=WLN),
   E(700,914,92,9,WLN,16),E(BX+18,914,100,16,WLN,18),ln('M330 900 C400 896 450 903 520 899 M760 890 C800 887 830 893 868 889 M380 926 C420 923 470 929 500 926',TBD,4),*O(DESK,TB,P('M94 877 L884 877 L890 884 L86 884 Z',TBL),c=WLN)]),
 ('jabot','body',(532,680),[*O(JAB,'#FFFFFF',P('M514 690 C508 730 502 770 498 802 L516 808 C516 766 520 726 522 690 Z','#D9DEEA'),P('M550 690 C556 730 562 770 566 800 L548 808 C546 768 543 728 542 690 Z','#D9DEEA'),c=RLN,w=7),
   *O('M468 640 C480 664 492 676 506 688 L560 688 C578 676 594 660 604 640 Z','#F4F5FA',c=RLN,w=7)]),
 ('robe','body',(536,872),[*[ln(d,GOD,5) for d in('M616 728 L616 758 M601 733 L631 733 M607 759 L625 759','M601 733 L595 746 L607 746 L601 733 M631 733 L625 746 L637 746 L631 733')],*O(SHLD,GO,P('M616 716 C609 721 602 723 594 724 C593 744 598 758 616 769 Z',GOL),c=GOD,w=6),
   ln(BODY,RLN),ln('M425 652 C430 690 440 714 451 737 L447 878',GO,11),ln('M649 652 C643 690 632 714 621 737 L609 878',GO,11),
   ln('M394 737 L678 737 M536 806 L536 878',RLN,5),P('M464 742 L484 742 L484 878 L460 878 Z',RBD),P('M588 790 L600 760 L597 878 L584 878 Z',RBD),P(BODY,RB)]),
 ('sparkA',None,(790,390),[sp(775,256,31),sp(812,512,13),E(246,298,6,6,GO)]),
 ('sparkB',None,(790,450),[sp(826,300,15),sp(768,622,27),E(815,578,6,6,GO)]),
 ('sparkL',None,(296,250),[sp(290,240,22)]),
]
NUL={'blL':('head',(430,478)),'blR':('head',(642,478)),'armN':('body',SHO),'head':('body',(536,640)),'body':(None,(536,876))}
WAVE=['joyL','joyR','foreW','armW']           # chỉ dùng khi chào
EXTRA={*WAVE,'shutL','shutR','rays','bulb','hit','dot1','dot2','dot3','bubble','puff'}
# ---- SVG
def svgshape(s):
    o=f' opacity="{s["op"]/100:g}"' if s['op']!=100 else ''
    st=f' stroke="{s["stroke"]}" stroke-width="{s["w"]}" stroke-linecap="round" stroke-linejoin="round"' if s['stroke'] else ''
    if s['k']=='e': return f'<ellipse cx="{s["x"]:g}" cy="{s["y"]:g}" rx="{s["rx"]:g}" ry="{s["ry"]:g}" fill="{s["fill"]}"{st}{o}/>'
    return f'<path d="{s["d"]}" fill="{s["fill"] or "none"}"{st}{o}/>'
def svg(names,vb,k=1): return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}">'+''.join(svgshape({**s,'w':s['w']*k}) for n,_,_,sh in reversed(L) if n in names for s in reversed(sh))+'</svg>\n'
HEAD={'lidL','lidR','pupL','pupR','sclL','sclR','brows','face','tuft','headshape','hornL','hornR','earL','earR','beard'}
def fav():
    o=lambda d,f:svgshape(P(d,f,LN,24));e=lambda *a:svgshape(E(*a))
    ear=tf(EAR,lambda x,y:(362+(x-362)*.7,376+(y-376)*.85))
    q=[o(HORN,HN),o(mir(HORN),HN),o(ear,PK),o(mir(ear),PK),o(HEAD_,FUR),svgshape(P(BLAZE,WH)),o(BEARD,WH),o(TUFT,WH)]
    for x in(430,642): q+=[e(x,450,46,56,EYE),e(x-14,430,18,18,'#FFFFFF')]
    q+=[e(536,524,40,24,PKD),svgshape(ln('M476 560 C490 592 520 592 536 566 C552 592 582 592 596 560',w=20))]
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="222 88 628 628">'+''.join(q)+'</svg>\n'
# ---- Lottie
def rgb(h): return [round(int(h[i:i+2],16)/255,4) for i in(1,3,5)]+[1]
def beziers(d):
    t=re.findall(TOK,d);i=0;out=[];cur=None;c=None
    while i<len(t):
        if t[i] in 'MCLZ': c=t[i];i+=1
        if c=='Z':
            v=cur['v']
            if len(v)>1 and v[0]==v[-1]: cur['i'][0]=cur['i'].pop();v.pop();cur['o'].pop()
            cur['c']=True;continue
        n=[float(x) for x in t[i:i+(6 if c=='C' else 2)]];i+=len(n)
        if c=='M': cur=dict(c=False,v=[n],i=[[0,0]],o=[[0,0]]);out.append(cur)
        elif c=='L': cur['v'].append(n);cur['i'].append([0,0]);cur['o'].append([0,0])
        else:
            p=cur['v'][-1];cur['o'][-1]=[round(n[0]-p[0],1),round(n[1]-p[1],1)]
            cur['v'].append(n[4:]);cur['i'].append([round(n[2]-n[4],1),round(n[3]-n[5],1)]);cur['o'].append([0,0])
    return out
S=lambda v:{'a':0,'k':v}
def lshape(s):
    if s['k']=='e': it=[{'ty':'el','p':S([s['x'],s['y']]),'s':S([2*s['rx'],2*s['ry']]),'d':1}]
    else: it=[{'ty':'sh','ks':S(b)} for b in beziers(s['d'])]
    if s.get('stroke'): it.append({'ty':'st','c':S(rgb(s['stroke'])),'o':S(100),'w':S(s['w']),'lc':2,'lj':2})
    if s.get('fill'): it.append({'ty':'fl','c':S(rgb(s['fill'])),'o':S(100),'r':1})
    it.append({'ty':'tr','p':S([0,0]),'a':S([0,0]),'s':S([100,100]),'r':S(0),'o':S(s['op'])})
    return {'ty':'gr','it':it}
def kf(fr,dim):
    k=[]
    for n,(t,v) in enumerate(fr):
        v=v if isinstance(v,(list,tuple)) else [v];e={'t':t,'s':list(v)}
        if n<len(fr)-1:
            m=len(v) if dim=='s' else 1
            e['i']={'x':[.55]*m,'y':[1]*m} if dim!='p' else {'x':.55,'y':1}
            e['o']={'x':[.45]*m,'y':[0]*m} if dim!='p' else {'x':.45,'y':0}
        k.append(e)
    return {'a':1,'k':k}
def lottie(name,op,anim,hide=(),front=()):
    """front: lớp đưa lên trên cùng (bàn che thân khi nhô lên)"""
    base=[l[0] for l in L];ind={n:i+1 for i,n in enumerate([*(n for n in base if n not in WAVE),*NUL,*WAVE])}
    order=[*front,*(n for n in base if n not in front),*NUL];lay=[]
    for n in order:
        sh=next((l for l in L if l[0]==n),None);p,pv=(sh[1],sh[2]) if sh else NUL[n]
        a=anim.get(n,{})
        if n in hide or (n in EXTRA and not a): continue
        ox,oy=(-X0,-Y0) if p is None else (0,0)
        ks={'a':S([*pv,0]),
            'p':kf([(t,[pv[0]+ox+v[0],pv[1]+oy+v[1],0]) for t,v in a['p']],'p') if 'p' in a else S([pv[0]+ox,pv[1]+oy,0]),
            's':kf([(t,[*v,100]) for t,v in a['s']],'s') if 's' in a else S([100,100,100]),
            'r':kf(a['r'],'r') if 'r' in a else S(0),'o':kf(a['o'],'o') if 'o' in a else S(100)}
        o={'ddd':0,'ind':ind[n],'nm':n,'ty':4 if sh else 3,'sr':1,'ks':ks,'ao':0,'ip':0,'op':op,'st':0,'bm':0}
        if p: o['parent']=ind[p]
        if sh: o['shapes']=[lshape(s) for s in sh[3]]
        lay.append(o)
    json.dump({'v':'5.7.0','fr':30,'ip':0,'op':op,'w':W,'h':H,'nm':name,'ddd':0,'assets':[],'layers':lay},open(name+'.json','w'),separators=(',',':'))
F=(100,100);Z=(0,0);AH,GH=-21,-45                       # góc tay và góc búa lúc chạm đế
def blink(ts,end): return {'s':[(0,F)]+[k for t in ts for k in((t,F),(t+3,(104,4)),(t+7,F))]+[(end,F)]}
shut=lambda ts,end:{'o':[(0,0)]+[k for t in ts for k in((t+1,0),(t+2,100),(t+4,100),(t+5,0))]+[(end,0)]}
def strikes(ts,end,back=24):
    """ts = khung hình búa chạm đế: lấy đà, đập, nảy nhẹ, về tư thế giơ"""
    A=[(0,0),(ts[0]-20,0)];G_=[(0,0),(ts[0]-20,0)]
    for i,t in enumerate(ts):
        A+=[(t-7,4),(t,AH),(t+3,AH+5),(t+6,AH)];G_+=[(t-6,2),(t,GH),(t+3,GH+8),(t+6,GH)]
    A+=[(ts[-1]+back,0),(end,0)];G_+=[(ts[-1]+back,0),(end,0)]
    hit=[(0,0)]+[k for t in ts for k in((t-1,0),(t,100),(t+5,100),(t+10,0))]+[(end,0)]
    hs=[(0,(50,50))]+[k for t in ts for k in((t-1,(50,50)),(t+5,(108,108)),(t+10,(116,116)))]+[(end,(50,50))]
    bl=[(0,F)]+[k for t in ts for k in((t-1,F),(t+1,(106,86)),(t+5,(98,104)),(t+9,F))]+[(end,F)]
    return {'armN':{'r':A},'grip':{'r':G_},'hit':{'o':hit,'s':hs},'block':{'s':bl}}
br=lambda n,per,a:[(i*per//2,(100+(a*.6 if i%2 else 0),100-(a if i%2 else 0))) for i in range(2*n+1)]
tw=lambda end,per,ph:[(t,(100,100) if (t//(per//2)+ph)%2==0 else (55,55)) for t in range(0,end+1,per//2)]
spark=lambda end,per:{'sparkA':{'o':[(t,100 if (t//(per//2))%2==0 else 25) for t in range(0,end+1,per//2)]},'sparkB':{'o':[(t,25 if (t//(per//2))%2==0 else 100) for t in range(0,end+1,per//2)]},'sparkL':{'s':tw(end,per,1)}}
def both(a,b,v): return {a:v,b:v}
def main():
    open('mascot.svg','w').write(svg({l[0] for l in L}-EXTRA,f'{X0} {Y0} {W} {H}'))
    open('mascot-mark.svg','w').write(svg(HEAD,'166 30 740 740',1.5))   # nét đậm hơn để rõ ở cỡ 32px
    open('favicon.svg','w').write(fav())
    lottie('mascot-idle',240,{**spark(240,80),**strikes((90,112),240),
     'body':{'s':br(4,60,1.4)},
     'head':{'r':[(0,0),(62,0),(78,-4),(90,-2),(102,-4),(112,-2),(130,0),(180,0),(192,4),(222,4),(240,0)],'p':[(i*30,(0,5 if i%2 else 0)) for i in range(9)]},
     **both('pupL','pupR',{'p':[(0,Z),(60,Z),(70,(-6,8)),(122,(-6,8)),(134,Z),(182,Z),(190,(6,0)),(222,(6,0)),(232,Z),(240,Z)]}),
     **both('blL','blR',blink([34,142,212],240)),**both('shutL','shutR',shut([34,142,212],240)),
     'earL':{'r':[(0,0),(20,0),(24,-9),(28,5),(32,-6),(37,0),(240,0)]},'earR':{'r':[(0,0),(160,0),(164,9),(168,-5),(172,6),(177,0),(240,0)]},
     'beard':{'r':[(0,0),(66,0),(80,4),(94,-4),(112,4),(130,0),(240,0)]}})
    dot=lambda o:{'s':[(0,(65,65)),*[(q+o+d,v) for q in(0,60) for d,v in((4,(65,65)),(13,(125,125)),(24,(65,65)))],(120,(65,65))]}
    lottie('mascot-thinking',120,{**spark(120,60),'dot1':dot(0),'dot2':dot(10),'dot3':dot(20),
     'bubble':{'s':[(0,F),(30,(104,103)),(60,F),(90,(104,103)),(120,F)]},'puff':{'p':[(0,Z),(30,(0,-7)),(60,Z),(90,(0,-7)),(120,Z)]},
     'body':{'s':br(3,40,1.5)},'head':{'r':[(0,4),(60,0),(120,4)],'p':[(i*20,(0,6 if i%2 else 0)) for i in range(7)]},
     **both('pupL','pupR',{'p':[(0,(-7,-7)),(50,(-7,-7)),(62,(6,-7)),(100,(6,-7)),(112,(-7,-7)),(120,(-7,-7))]}),
     **both('blL','blR',blink([30,78],120)),**both('shutL','shutR',shut([30,78],120)),'brows':{'p':[(0,(0,-10)),(60,Z),(120,(0,-10))]},
     'armN':{'r':[(0,0),(60,3),(120,0)]},'grip':{'r':[(0,0),(60,-5),(120,0)]},
     'beard':{'r':[(0,-4),(60,4),(120,-4)]},'earL':{'r':[(0,4),(60,-5),(120,4)]},'earR':{'r':[(0,-5),(60,4),(120,-5)]}},hide=('sparkL',))
    # answer: bật đèn (0-28) -> gõ búa ở 54, 76 -> về dáng chờ; khung đầu và cuối trùng dáng chờ
    lottie('mascot-answer',114,{**strikes((54,76),114,26),
     'body':{'s':[(0,F),(5,(102.4,96)),(12,(98,103)),(20,F),(114,F)]},
     'head':{'r':[(0,0),(34,0),(46,-4),(54,-1),(68,-4),(76,-1),(92,0),(114,0)],'p':[(0,Z),(5,(0,10)),(12,(0,-12)),(20,Z),(114,Z)]},
     **both('pupL','pupR',{'p':[(0,Z),(8,(0,-9)),(30,(0,-9)),(40,(-6,8)),(84,(-6,8)),(92,Z),(114,Z)]}),
     **both('blL','blR',{'s':[(0,F),(3,(104,4)),(8,F),(88,F),(91,(104,4)),(95,F),(114,F)]}),**both('shutL','shutR',shut((0,88),114)),
     'brows':{'p':[(0,Z),(9,(0,-16)),(32,(0,-16)),(42,Z),(114,Z)]},
     'earL':{'r':[(0,0),(9,10),(18,-5),(25,0),(114,0)]},'earR':{'r':[(0,0),(9,-10),(18,5),(25,0),(114,0)]},
     'beard':{'r':[(0,0),(46,4),(56,-4),(76,4),(92,0),(114,0)]},
     'bulb':{'s':[(0,Z),(6,Z),(14,(108,108)),(20,(94,94)),(25,F),(88,F),(94,(108,108)),(102,Z),(114,Z)],'r':[(0,-12),(14,8),(22,-4),(28,0),(114,0)]},
     'rays':{'s':[(0,Z),(13,Z),(20,(106,106)),(28,(96,96)),(40,(103,103)),(54,(96,96)),(68,(103,103)),(84,F),(92,Z),(114,Z)],'o':[(0,0),(13,0),(17,100),(88,100),(92,0),(114,0)]},
     'sparkA':{'o':[(0,100),(16,40),(30,100),(114,100)]},'sparkB':{'o':[(0,25),(24,100),(84,100),(114,25)]}})
def hello(name,t0,end,enter):
    """Vẫy tay chào. enter=True: nhô lên từ sau bàn rồi vẫy; False: đang ngồi sẵn thì giơ tay vẫy. Khung cuối trùng dáng chờ."""
    w=[(t0+8+i*8,a) for i,a in enumerate((-16,15,-14,15,-14,12))];e=w[-1][0]+7;c=e+9          # c: tay về lại mặt bàn
    arm=[(0,0),(t0+6,-6),(t0+12,0)] if enter else [(0,30),(t0-4,30),(t0+7,-6),(t0+13,0)]
    fore=[(0,0)] if enter else [(0,-125),(t0-4,-125)]
    vis={'o':([(0,100)] if enter else [(0,0),(t0-5,0),(t0-4,100)])+[(c-3,100),(c-1,0),(end,0)]}
    rest={'o':([(0,0)] if enter else [(0,100),(t0-4,100),(t0-2,0)])+[(c-4,0),(c-2,100),(end,100)],'s':[(0,F),(c-3,F),(c+2,(103,94)),(c+6,F),(end,F)]}
    j0,j1=t0+20,t0+46                                                                      # cười híp mắt
    joy={'o':[(0,0),(j0,0),(j0+2,100),(j1,100),(j1+2,0),(end,0)]}
    bl={'s':[(0,F),(j0-2,F),(j0+1,(104,3)),(j1+1,(104,3)),(j1+4,F),(end,F)]}
    an={'o':[(0,100),(j0,100),(j0+2,0),(j1,0),(j1+2,100),(end,100)]}
    a={**{k+x:an for k in('lid','pup','scl') for x in 'LR'},**both('blL','blR',bl),**both('joyL','joyR',joy),'armW':{'r':arm+[(e,0),(c,30),(end,30)],**vis},'foreW':{'r':fore+[*w,(e,0),(c,-125),(end,-125)],**vis},'hand2':rest,
     'head':{'r':[(0,0),(t0+4,0),(t0+12,5),(t0+30,2),(t0+46,5),(e+2,0),(end,0)],'p':[(0,Z),(t0+8,Z),(t0+14,(0,-8)),(t0+22,Z),(t0+30,(0,-8)),(t0+38,Z),(t0+46,(0,-6)),(t0+54,Z),(end,Z)]},
     'brows':{'p':[(0,Z),(t0,Z),(t0+8,(0,-14)),(e,(0,-14)),(c,Z),(end,Z)]},
     'earL':{'r':[(0,0),(t0+4,0),(t0+10,-9),(t0+18,6),(t0+26,-6),(t0+34,0),(end,0)]},'earR':{'r':[(0,0),(t0+4,0),(t0+10,9),(t0+18,-6),(t0+26,6),(t0+34,0),(end,0)]},
     'beard':{'r':[(0,0),(t0+8,5),(t0+20,-5),(t0+34,4),(t0+48,-3),(e+4,0),(end,0)]}}
    if enter: a['body']={'p':[(0,(0,900)),(3,(0,900)),(14,Z),(end,Z)],'s':[(0,F),(11,F),(16,(95,107)),(21,(103,96)),(27,F),(end,F)]}
    lottie(name,end,a,hide=('sparkA','sparkB','sparkL'),front=('hand2','block','desk') if enter else ())
def icons():
    import cairosvg,io
    from PIL import Image
    png=lambda src,n:Image.open(io.BytesIO(cairosvg.svg2png(url=src,output_width=n,output_height=n))).convert('RGBA')
    im=[png('favicon.svg',n) for n in(16,32,48,64)];im[-1].save('favicon.ico',sizes=[(i.width,i.height) for i in im],append_images=im[:-1])
    a=Image.new('RGBA',(180,180),'#FAF9F6');m=png('mascot-mark.svg',164);a.alpha_composite(m,(8,8));a.convert('RGB').save('apple-icon.png')
if __name__=='__main__':
    main()
    hello('mascot-hello',22,104,True);hello('mascot-wave',10,92,False)
    if '--icon' in sys.argv: icons()
