/* g4ec.h - 外部声明源文件 */



#include <math.h>
#include "g4ecma.h"
#include "g4ecty.h"

extern SControllerParam CTRL_PARAM_SAM[3];
extern unint32  countSate;
extern unint32  countPublic;
extern unint32  countMode; 					/* 控制周期计数器 */
extern unint16  flgPRSAM;						/* 搜索太阳失效标志 */

extern unint16  flg128INT;
extern unint08  GC;
extern volatile unint08	 	    Count160ms;
extern volatile unint08	       flgGryoCalc;
extern volatile unint16  	    flg160INT;		/* 160ms周期计数标志 */
extern volatile unint08        countInt32ms;   /* 32ms中断计数器 */
extern volatile unint32        mFTdata;		/* 重要数据 */
extern  float32 	           VG[9][3];   	/* 陀螺安装阵 */
extern  unint08 	           nouse ;			/* 无用 */



/*************************************结构体********************************************/
extern  SAttitude              mAttitude;		/* 姿态 */
extern  SDSSData               mDSSData;		/* 数太数据 */
extern  SGyroData           	mGyroData;		/* 陀螺数据 */
extern  SController            mController[3];	/* 控制器 */
extern  SFratemodulator        mModulator[3];	/* 伪速率状态量 */
extern  SThrDistribute         mThrDistribute;	/* 软件喷气变量 */
extern  SFWarning              mFWarning;
extern  unint08                b_tmBuff[32];    /* 遥测数据 */

/* --------函数声明-------- */
extern void AppInit(void);
extern void PeriodControl(void);



extern void ModeControl(void);
extern void SAMSubModeDamp(const float32 *rate, const float32 max, unint32 countPublic, unint32 countMode, unint08 flgMode);
extern void SAMSubModePitch(const unint32 flgSP, const SDSSData *pSDS, unint32 countPublic, unint32 countMode, unint08 flgMode, SController* pCtrl);
extern void SAMSubModeRoll(const unint32 flgSP, const SDSSData *pSDS, unint32 countPublic, unint32 countMode, unint08 flgMode, SController* pCtrl);
extern void SAMSubModeCruise(const unint32 countMode, unint08 Count160ms, SFWarning mFWarning);
extern void FaultJudgeProceed(void);
extern void Input(void);
extern void GyroPick(SGyroData *pGryoData);
extern void GyroProceed(void);
extern void SavePowerWord(void);
extern void Inputproceed(void);
extern void LimitControllerInput(void);
extern void LimitCtrlAngleInput(const SAttitude *pSA, SController *pSCtrl, float32 max);
extern void LimitCtrlRateInput(const SAttitude *pSA, SController *pSCtrl, float32 max);
extern void ThreeAxisController(void);
extern void PseudoRateModulator(SFratemodulator *pModulator, float32 h1);
extern void ThrusterCtrlLogic(void);
extern void SwitchSS(void);
extern void ThrABAutoChoose(void);
extern void SoftFaultJudgeSP(void);
extern void SoftFaultProceedSP(void);
extern void NoctrlJudge(void);
extern float32 DiviationToFloat(unint16 input, unint16 mask, unint16 offset, float32 LSB);
extern float32 TripleFabsMax(float32 fx1, float32 fy2, float32 fz3);
extern float32 LimitFloat32(float32 fin, float32 fbound);
extern float32 ModPNHP(float32 x, float32 halfperiod);
extern unint32 FTRead(void);
extern unint32 Tr32Uint(  volatile unint32  *pA, volatile unint32  *pB, volatile unint32 *pC);
extern unint08 Tr32Uint08(volatile unint08  *pA, volatile unint08  *pB, volatile unint08 *pC);
extern float32 Tr32Float(volatile float32  *pA, volatile float32  *pB, volatile float32  *pC);
extern void Delay(unint16 delaytime);


extern void CalculateGyroRs(SGyroData *pGyroData);
extern void CalculateGyroDg(SGyroData *pGyroData);
extern unint08 MatrixInv33F(float32 *inv, const float32 *src);
extern void MatrixVectorMul(float32 *a, float32 *b, float32 *c, unint08 m, unint08 n);

extern void GyroChoose(SGyroData *pGyroData);
extern void MatrixTran(float32 *tran, const float32 *mat, unint08 nrow, unint08 ncol);
extern void MatrixMulti(float32 *product,const float32 *faciend,const float32 *multiplier, unint08 nrow, unint08 nrc, unint08 ncol);
extern void InitVar(void);
extern void TcProcess(void);


extern unint32 GetUartData(const unint32 len, const unint32 addr, unint08 *data);
extern void B_TcProcess(unint08* tcaData);
extern void SendUartData(const unint08 *data, const unint32 len,  const unint32 addr);

extern void CheckCal(const unint32 len, const unint08 *pkv, unint08 *chksum);
extern void DSSDataGet(SDSSData *pDSSData);
extern void GyroDataRecv(void);
extern void JetDataGet(void);









