#include "rtklib.h"
/* Reference values from RTKLIB: IONEX grid nodes (readtec) and Klobuchar vertical delay (ionmodel, elevation 90 deg). */
int main(int argc,char**argv){
  if(!strcmp(argv[1],"tec")){
    nav_t nav={0}; readtec(argv[2],&nav,0);
    printf("epoch_h,lat,lon,tecu\n");
    double la[]={60,45,30,15,0,-15,-30,-87.5,87.5}, lo[]={-180,-100,-60,-10,10,30,75,135,180};
    for(int k=0;k<nav.nt;k++){ tec_t*t=nav.tec+k; double ep[6]; time2epoch(t->time,ep);
      for(int a=0;a<9;a++)for(int b=0;b<9;b++){
        int i=(int)floor((la[a]-t->lats[0])/t->lats[2]+0.5), j=(int)floor((lo[b]-t->lons[0])/t->lons[2]+0.5);
        printf("%g,%g,%g,%.1f\n",ep[3]+24*(ep[2]-4),la[a],lo[b],t->data[i+t->ndata[0]*j]);
      }}
  } else {
    double ion[8]={0.9313E-08,0.1490E-07,-0.5960E-07,-0.1192E-06,0.8806E+05,0.4915E+05,-0.1311E+06,-0.3277E+06};
    double ep0[6]={2021,4,28,0,0,0}; gtime_t t0=epoch2time(ep0);
    double la[]={0,15,30,45,60,-30,-15}, lo[]={31,-9,75,-60,-100,10,135};
    printf("sec_of_day,lat,lon,delay_m\n");
    for(int e=0;e<12;e++)for(int a=0;a<7;a++)for(int b=0;b<7;b++){
      double pos[3]={la[a]*D2R,lo[b]*D2R,0}, azel[2]={0,PI/2};
      printf("%d,%g,%g,%.6f\n",e*7200,la[a],lo[b],ionmodel(timeadd(t0,e*7200),ion,pos,azel));
    }
  }
  return 0;
}
