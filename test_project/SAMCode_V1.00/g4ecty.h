/* g4ecty.h - 结构体定义源文件 */



/* --------基本数据类型-------- */
typedef unsigned char   unint08;
typedef signed   char   siint08;
typedef signed   int    siint16;
typedef unsigned int    unint16;
typedef signed   long   siint32;
typedef unsigned long   unint32;
typedef float           float32;

   	
/* --------结构体定义-------- */
/* 基本数据类型之间转换 */
typedef union TAG_DATA_TYPE_CONVERT
{
      
    unint08 ui08[4];				 	/* 单精度数据转化为1个4字节整型数 */  
    float32 flt32;                   	
    unint32 ui32;                    	
                                     	
} UDTConvert;                        	
                                     	
/* 姿态结构 */                       	
typedef struct TAG_ATTITUDE_PARA     	
{                                    	
	                                 	
	float32 	angle[3];			 	/* 三轴姿态角 */
	float32 	rate[3]; 			 	/* 三轴角速度 */
	                                 	
}SAttitude;

/* 敏感器输入结构 */
typedef struct TAG_DSS_DATA
{	
	unint32     stateFlag_A;			/* 主份加电 */
	unint32     stateFlag_B;			/* 备份加电 */
	float32 	royaw;
	float32 	piyaw;
    unint32     flgSP;					/* 太阳可见标志 */
}SDSSData;

/* 陀螺数据 */
typedef struct TAG_DIGITAL_GYRO_DATA
{

    unint08		countPick[9];		 	/* 陀螺原始数据处理时,剔野计数器 */   
    float32 	Gi[3];				 	/* 陀螺角度积分 */
    float32 	wa[9];				 	/* 陀螺角速度模拟 */
    float32 	wal[9];				 	/* 上周期陀螺角速度模拟量 */
 	unint08		JoinTotal;           	/* 参加定姿的陀螺个数 */
 	unint16 	gyroStatus0;		 	/* 陀螺状态旧 */
 	unint16 	gyroStatus1;		 	/* 陀螺状态新 */
    float32 	W[3];				 	/* 陀螺算出的角速度 */
    unint08		SignFlag[9] ; 		 	/* 参加定姿的陀螺序号 */    
	float32 	Rtemp[3][5];		 	/* 矩阵计算结果 */
	unint32		stateFlag[9];			/* 陀螺加电状态 */
	
} SGyroData;

/* 控制器输入结构 */
typedef struct TAG_CONTROLLERIN
{
    
    float32 	Up;						/* 输入参数 */
    float32 	Ud;						/* 输入参数 */
    float32 	fy;						/* 输出 */
    
}SController;

/* 控制器参数结构 */
typedef struct TAG_CONTROLLER_PARAM
{
    
    float32 	Kp;             		/* PD参数 */
    float32 	Kd;             		/* PD参数 */
    float32 	h1;             		/* 开坎值 */
    
} SControllerParam;

/* 伪速率调制器结构 */
typedef struct TAG_FALSE_RATE_MODULATOR
{
	
	float32 	u;						/* 输入信号,即控制器输出 */
	float32 	r;						/* 反馈信号 */
	unint08 	Yp;						/* 脉冲方向输出 */
	unint08 	Yn;						/* 脉冲方向输出 */
	                            	
}SFratemodulator;

/* 14个10N推力器按2ms输出 */
typedef struct TAG_UPS_2MS
{	
	unint16 flgABChoose;				/* 推力器分支选择标志 */
    unint08 wPulse;         			/* 推力器输出缓冲区,32个2ms中断时输出的10N脉冲字 */
	unint08 stateFlag[2];				/* 推力器加电状态 stateFlag[0]主份，stateFlag[1]备份， 取值为1时加电，0时断电*/
    
} SThrDistribute;

/* 故障警报 */
typedef struct TAG_FAULT_WARNING
{
	unint08 CWsp;
	unint08 CWtf;
	
    unint08 Wsp;                        /* 太阳敏感器软件故障报警 */	
    unint08 Wtf;                        /* 喷气频繁软件故障报警 */
    unint08 Wav;
    
    unint08 flgups;						/* UPS切换标志 */
    unint08 flgModeChange;				/* 模式切换标志 */
    
	unint16 countAV;
    unint16 countSPLost;				/* 太敏丢失计数器 */
    unint16 countSPSeen;				/* 太敏可见计数器 */
    unint16 countSPset;					/* 切换太敏计数器 */
    unint16 countUPSpc;					/* 第二次搜索切换UPS程控计数器 */
     
} SFWarning;


















