/* app.c - 主功能实现源文件 */
/* 版权  北京控制工程研究所软件中心 */

#include "g4ec.h"
#define zrm 1
/* --------接口变量定义-------- */





/* 功能：应用软件主函数 */
void main(void)
{

	AppInit() ;												/* 初始化 */

	PeriodControl();										/* 周期控制 */

}

/* 功能：应用软件初始化 */
void AppInit(void)
{

	/* 变量初始化 */
    InitVar();

    /* 部件加电 */
	DevControl() ;

    /* 中断设置 */
    ADDR_WRITE(0x8083, 0x1);

	return;
}

/* 功能：周期控制 */
void PeriodControl(void) {

	do														/* 控制周期循环160ms */
	{
		TcProcess();										/* 遥控指令采集及处理 */

		Input() ;											/* 数据采集 */

		Inputproceed() ;									/* 包含：1 陀螺数据处理 2 姿态角和角速度赋值  */

		ModeControl() ;										/* 模式处理 */

		LimitControllerInput() ;							/* 在进入控制器运算之前，需要计算控制量并进行限幅处理 */

		ThreeAxisController() ;								/* 控制器模块 */

		FaultJudgeProceed() ;								/* 故障判断和处理 */

		
		flgGryoCalc = FALSE  ;								/* 主程序中清陀螺计算标志 */

		countSate++ ;										/* 星时计数器 */

		if (countSate > 0xFFFFFFF0)							/* 星时计数器 */
		{
			countSate = 4000 ;
		}

		/* 打包并发送遥测数据 */
    	TMProcess();

		/* 判断160ms定时器标志 */
		while (flg160INT != 0xCCCC)							/* 160ms计时时间未到 */
		{
			;
		}

		/* 清中断定时标志 */
		flg160INT = 0x3333 ;								/* 清160ms标志；下一个160ms计数开始 */

	} while(1) ;
	
	return;
}

/* 功能：变量初始化 */
void InitVar(void) {

	flg160INT = 0x3333 ;									/* 160ms中断标志：未到160ms */
	flgPRSAM = 0x3333 ;										/* 搜索太阳失效标志， 0x3333表示失效 */

	mGyroData.gyroStatus0 = 0 ;								/* 陀螺状态（前一周期） */
	mGyroData.gyroStatus1 = 0 ;								/* 陀螺状态（当前周期） */

	/* 计数器初始化 */
	countSate    = 0 ;										/* 星时计数器 */
	countPublic  = 0 ;										
	countMode    = 0 ;										/* 控制周期计数 */
	countInt32ms = 0 ;										/* 32ms计数器 */
	

	mFWarning.countSPLost = 0 ;								/* SP丢失计数 */
	mFWarning.countSPSeen = 0 ;								/* SP可见计数 */
	mFWarning.countSPset  = 0 ;								/* 清切换太敏计数器 */
	mFWarning.countUPSpc  = 0 ;

	/* 三取二分区初始化 */
	TR32_FLGMODE_VALUE(SAM_DAMP) ;							/* 默认速率阻尼方式 */
	TR32_BIAS_WXRO_VALUE(0.0f) ;							/* 角速度偏置量清零 */
	TR32_BIAS_WYPI_VALUE(0.0f) ;							/* 角速度偏置量清零 */

	mThrDistribute.wPulse = 0x0 ;							/* 将12个10N推力器对应变量输出清零 */

	/* 伪速率状态量清零 */
	mModulator[0].r = 0.0f ;
	mModulator[1].r = 0.0f ;
	mModulator[2].r = 0.0f ;

	flgGryoCalc = FALSE ;                                   /* 初始化清陀螺计算标志 */

	return;
}

/* 功能：32ms定时器中断, 外部中断0 */
void Int32ms(void)		/* interrupt 0 */
{
	/* 32ms定时计数, 为0/1/2/3交替, 拼成160ms */
	countInt32ms = countInt32ms % 5 ;

	if (countInt32ms == 0x4)
	{
		countInt32ms++ ;									 /* 32ms计数器增加 */

		mThrDistribute.wPulse = 0 ;	 						 /* 软件清喷气变量 */
		flg160INT = 0xCCCC ;         						 /*  160ms计时时间到：置160ms标志 */
	}
	else if (countInt32ms == 0x3)
	{
		if (flgGryoCalc == FALSE)							 /* 如果陀螺计算标志未置，不计算矩阵，直接喷气 */
		{
			if (mFWarning.Wav == FALSE)
			{
				countInt32ms++ ;							 /* 32ms计数器增加 */

				ADDR_WRITE(0x8008, (mThrDistribute.wPulse & 0xFC)) ;	 /* 喷气 D2-D7分别为2-7AB */
			}
			else
			{
				countInt32ms++ ;							/* 32ms计数器增加 */
			}
		}
	}
	else
	{
		countInt32ms++ ;									/* 32ms计数器增加 */
	}

	return ;
}

/* 功能：上电初始化部件加电 */
void DevControl(void)
{
	ADDR_WRITE(0x881A, 0xEB92);		/* 串口发送陀螺加电指令 */

	ADDR_WRITE(0x8000, 0x01);		/* 开太敏，输出使能 */

	ADDR_WRITE(0x8008, 0xFC);		/* 推力器使能 */
	
	return ;
}

/* 功能：EC模式控制 */
void ModeControl(void)
{
	unint32 flgModetmp1;
	

	flgModetmp1 = TR32_FLGMODE() ;						    /* 三区读出方式字 */

    countMode++ ;											/* 控制周期计数累加 */

    if (flgModetmp1 == SAM_DAMP)							/* SAM子模式转换控制 */
    {
        SAMSubModeDamp(&mAttitude.rate[0], 0.15f, countPublic, countMode, SAM_DAMP) ;			/* SAM速率阻尼方式 */
    }
    else if (flgModetmp1 == SAM_PITCH)
    {
        SAMSubModePitch(&mDSSData, countPublic, countMode, SAM_PITCH, &mController[0]) ;		/* SAM俯仰搜索方式 */
    }
    else if (flgModetmp1 == SAM_ROLL)
    {
        SAMSubModeRoll(&mDSSData, countPublic, countMode, SAM_ROLL, &mController[0]) ;			/* SAM滚动搜索方式 */
    }
    else if (flgModetmp1 == SAM_CRUISE)
    {
        SAMSubModeCruise(countMode, Count160ms, mFWarning) ;									/* SAM巡航方式 */
    }
    else
    {
    	TR32_FLGMODE_VALUE(SAM_DAMP) ;			            /* R534 若方式字不为规定的4种方式，则默认进入速率阻尼方式 */
    }

	return ;
}

/* 功能：速率阻尼 */
void SAMSubModeDamp(const float32 *rate, const float32 max, unint32 countPublic, unint32 countMode, unint08 flgMode)
{
    float32 fabsmax ;										/* 临时：绝对值最大 */

    fabsmax = TripleFabsMax( rate[0], rate[1], rate[2] ) ;	/* 求三轴姿态角速度最大值 */

    if ( fabsmax < max )		 							/* 三轴姿态角速度均小于0.15度/秒 */
    {
        countPublic++ ;										/* 方式计数器 */
    }

    /* 若700Ts角速度都小于0.07度/s 或 速率阻尼持续时间大于128秒时,置俯仰角速度偏置为-0.5度/s, 转入俯仰搜索 */
    if (( countPublic > 350 ) || ( countMode > 1000 ))
    {
		flgMode = SAM_PITCH ;
        TR32_FLGMODE_VALUE(flgMode) ;						/* 转入俯仰搜索方式 */
        TR32_BIAS_WYPI_VALUE(-0.5f) ;						/* 俯仰角偏置0.5度 */

        countMode = 0 ;									    /* 清控制周期计数器 */
        countPublic = 0 ;									/* 方式计数器 */
    }

    return ;
}

/* 功能：俯仰搜索 */
void SAMSubModePitch(const SDSSData *pSDS, unint32 countPublic, unint32 countMode, unint08 flgMode, SController* pCtrl)
{
    
    float32 pirawtmp  ;

    if ( pSDS->flgSP == 1 )						   		    	/* 若SP标志为见太阳 */
    {
    	pirawtmp =  ABS( pSDS.piyaw )  ;

    	if ( pirawtmp > 1.0f )								/* 太敏俯仰测量角 > 1度 */
    	{
        	countPublic++ ;									/* 方式计数器 */

		    if ( countPublic > 16 )    						/* 持续12TS,则太阳搜索完成,转巡航 */
		    {
				TR32_BIAS_WYPI_VALUE( 0.0f ) ;				/* 清俯仰偏置 */

		        /* 转入SAM巡航方式 */
				flgMode = SAM_CRUISE ;
		        TR32_FLGMODE_VALUE(flgMode) ;				/* 置巡航方式字 */
		        countMode = 0 ;								/* 清控制周期计数 */
		        countPublic = 0 ;							/* 方式计数器 */
		    }
		    else											
		    {
		    	pCtrl[0].Up = 0.0f ;					/* 清清控制量 */
		    	pCtrl[1].Up = 0.0f ;					/* 清清控制量 */
		    	pCtrl[2].Up = 0.0f ;					/* 清清控制量 */

		    }
    	}
	}
    else
    {
        countPublic = 0 ;								     /* 方式计数器 */
    }



    if (countMode > 5625)									 /* 若720秒太阳仍不出现,置ωx=0.5度/秒,ωy=0度/秒,转滚动搜索 */
    {
		flgMode = SAM_ROLL ;
        TR32_FLGMODE_VALUE(flgMode) ;						/* 转入SAM滚动搜索方式 */
        TR32_BIAS_WXRO_VALUE(0.5f) ;
        TR32_BIAS_WYPI_VALUE(0.0f) ;

        countMode = 0 ;										/* 控制周期计数器 */
        countPublic = 0 ;									/* 方式计数器 */

    }

	return ;
}

/* 功能：滚动搜索 */
void SAMSubModeRoll(const SDSSData *pSDS, unint32 countPublic, unint32 countMode, unint08 flgMode, SController* pCtrl)
{
    
    float32 tmproyaw ;

    if (pSDS->flgSP == 0x1)										/* 若SP=1 */
    {
    	tmproyaw = ABS(pSDS->royaw) ;

    	if ( tmproyaw > 1.0f )								/* 限幅 */
    	{
        	countPublic++ ;									/* 方式计数器计数 */

        	if (countPublic > 16)							/* 方式计数器13=2.08s 〉2.048s */
        	{
				flgMode = SAM_CRUISE ;
        		TR32_FLGMODE_VALUE(flgMode) ;				/* 转入SAM巡航方式 */
        		TR32_BIAS_WXRO_VALUE(0.0f) ;
        		countMode = 0 ;								/* 控制周期计数器 */
        		countPublic = 0 ;							/* 方式计数器清零 */

        	}
        	else
        	{
        		pCtrl[0].Up = 0.0f ;
        		pCtrl[1].Up = 0.0f ;
        		pCtrl[2].Up = 0.0f ;
        	}
    	}
    }
    else
    {
        countPublic = 0 ;									/* 方式计数器清零 */
    }


    if (countMode > 6250)								    /* 若800s太阳仍不出现,置ωx=0度/秒,ωy=-0.5度/秒,重新俯仰搜索 */
    {
		flgMode = SAM_PITCH ;
    	TR32_FLGMODE_VALUE(flgMode) ;						/* 转入SAM俯仰搜索方式 */
    	TR32_BIAS_WXRO_VALUE(0.0f) ;
    	TR32_BIAS_WYPI_VALUE(-0.5f) ;

    	countMode = 0 ;										/* 控制周期计数器 */
    	countPublic = 0 ;									/* 方式计数器清零 */

        if (flgPRSAM == 0x3333)      						/* bPRSFlag = false  搜索太阳失效 */
        {
           SwitchSS() ;
           flgPRSAM = 0xCCCC ;

        }
        else
        {
        	flgPRSAM = 0x3333 ;

    		mFWarning.flgups = TRUE ;						/* 第二次搜索不成功, 切UPSE */
    		mFWarning.countUPSpc = 0 ;
        }
    }

	return ;
}

/* 功能：巡航 */
void SAMSubModeCruise(const unint32 countMode, unint08 Count160ms, SFWarning mFWarning)
{



	if (countMode == 4000)									/* 进入模式4000周期，512s */
	{
		mFWarning.CWsp = TRUE ;								/* 允许SP报警 */
	}

	return ;
}

/* 功能：故障判断与处理 */
void FaultJudgeProceed(void)
{
	if ((mFWarning.CWsp == TRUE) && (mFWarning.Wsp == FALSE))
    {

        SoftFaultJudgeSP() ;							    /* 太敏丢失判断 */
    }

    if ((mFWarning.CWsp == TRUE) && (mFWarning.Wsp == TRUE))
    {
    	SoftFaultProceedSP() ;								/* 太敏丢失处理 */
    }

    NoctrlJudge() ;											/* 不控判断 */

	return ;
}



/* 功能：部件状态数据采集 */
void Input(void)
{	
	/* 陀螺数据采集 */
	GyroStateGet(9, &mGyroData.stateFlag[0], &mGyroData.wa[0]);

	/* 太敏数据采集 */
	DSSDataGet(&mDSSData);

	/* 推力器数据采集 */
	JetDataGet();

    return;
}

/* 推力器数据采集 */
void JetDataGet(void)
{
	if((ADDR_READ(0xE000) & 0x4) == 0x4)
	{
		mThrDistribute.stateFlag[0] == 1;
	} 
	else
	{
		mThrDistribute.stateFlag[0] == 0;
	}


	if((ADDR_READ(0xE000) & 0x8) == 0x8)
	{
		mThrDistribute.stateFlag[1] == 1;
	}
	else
	{
		mThrDistribute.stateFlag[1] == 0;
	}

	ThrABAutoChoose();										/* 开LV14BASA和LV23BASB后，置标志 */

	return;
}

void GyroStateGet(unint32 NumGyro, unint32 *stateFlag, float32 *wa)
{
	unint32 i;
	unint08 gyroRecvData[30];
	unint08 gyroSendData[2];

	gyroSendData[0] = 0xEB;
	gyroSendData[1] = 0x91;

	SendUartData(&gyroSendData[0], 2, 0x881A);					/* 发送陀螺取数指令 */

	Delay(500);									        		/* 5ms, 10us当量 */
	
	GetUartData(30, 0x881C, &gyroRecvData[0]);
	
	/* 陀螺数据通讯处理 */
	if ( (gyroRecvData[0] == 0xEB) && (gyroRecvData[1] == 0x91) )
	{		
		for ( i = 0; i < NumGyro; i++ )
		{
			/* 陀螺脉冲计数1-9 */
			wa[i] = DIVIATION_TO_FLOAT_FOG((gyroRecvData[2 + i*2] << 8) | (gyroRecvData[2 + i*2 + 1]));
			
			/* 陀螺加电状态1-9 */
			stateFlag[i] = gyroRecvData[19 + i];
		}	
	}

	return;
}

/* 太敏数据采集 */
void DSSDataGet(SDSSData* pDSSData)
{
	unint08 si;
	unint08 tmp_ad_start;
	unint08 stateFlag;
	unint16 wd;
	unint16 tmp_hi8, tmp_lo4;

	pDSSData->stateFlag_A = 0;
	pDSSData->stateFlag_B = 0;

	pDSSData->flgSP = (ADDR_READ(0xE000) >> 5) & 0x01 ;	

	/* 读模拟量 */
	for ( si = 0; si < 2; si++ )
	{	
		/* 太敏加电状态采集 */
		stateFlag = ADDR_READ(0xC000) & 0x3; 				/* 复用tmp_ad_start变量，采集太敏加电状态 */
		
		if ((stateFlag & 0x1) == 0x1) 						/* 主份 */
		{
			pDSSData->stateFlag_A = 1;
		}

		if ((stateFlag & 0x2) == 0x2) 						/* 备份 */
		{
			pDSSData->stateFlag_B = 1;
		}
	}


	/* 确认太敏加电后通过AD采集滚动俯仰角度 */
	if (stateFlag > 0)									
	{
		ADDR_WRITE(0xA100, (0xC + si));							/* 选择通道 */
		Delay(500);									        	/* 500us,1us当量 */
		/* 启动AD转换 */
		tmp_ad_start = ADDR_READ(0xA000) ;						/* 读地址0xA000启动AD转换 */
		Delay(40);									        	/* 40us,1us当量 */
		tmp_lo4 = ADDR_READ(0xA003) ;							/* 0xA003 低4位;8位数据宽度,高4位有效*/
		tmp_hi8 = ADDR_READ(0xA001) ;							/* 0xA001 高8位 */
		/* 拼12位AD转换数据 */
		wd = ((tmp_hi8 << 4) & 0x0FF0 ) | ((tmp_lo4 >> 4) & 0xF) ;
		switch(si)
		{
			case 0:
				pDSSData->royaw = DIVIATION_TO_FLOAT_DSS(wd) ;	/* SS1 滚动角度 */
				break ;
			case 1:
				pDSSData->piyaw = DIVIATION_TO_FLOAT_DSS(wd) ;	/* SS2 俯仰角度 */
				break ;
			default:
				break ;
		}
	}

	return;
}

/* 功能：陀螺剔野处理 */
void GyroPick(SGyroData *pGyroData)
{
    unint08 iy ;
    float32 tmpgi ;

    for ( iy = 0 ; iy < 9 ; iy++ )
    {

        tmpgi = ABS(pGyroData->wa[iy] - pGyroData->wal[iy]) ;	/* 角度增量剔野处理 */

        if (tmpgi > 0.048f)    								/* 剔野限0.048°/s */
        {
            pGyroData->countPick[iy]++ ;						/* 野值计数器 */

            if (pGyroData->countPick[iy] < 6)   				/* 没有6次连续野值 */
            {
                pGyroData->wa[iy] = pGyroData->wal[iy] ;		/* 用上周期的值代替本周期的值 */

            }
            else                                			/* 连续6周期野值 */
            {
                pGyroData->wal[iy] = pGyroData->wa[iy] ;		/* 用本周期的值代替上周期的值 */

                pGyroData->countPick[iy] = 0 ;				/* 替代后，野值计数器清零 */

            }
        }
        else                     							/* 没有超出剔野限 */
        {
            pGyroData->wal[iy] = pGyroData->wa[iy] ;			/* 用新值 */

            pGyroData->countPick[iy] = 0 ;					/* 野值计数器清零 */

        }
    }

    return ;

}

/* 功能：陀螺数据处理 */
void GyroProceed(void)
{
    float32 dgi[2] ;

    GyroPick(&mGyroData) ;										    /*  B1：剔野 */

    /* B2：计算三轴角速度 */
    GyroChoose(&mGyroData) ;											/* 陀螺选择 */
	CalculateGyroRs(&mGyroData) ;
    CalculateGyroDg(&mGyroData) ;										/* 陀螺三轴角速度计算 */

    /* SAM不进行陀螺漂移补偿 */
    dgi[0] = mGyroData.Gi[0] + mGyroData.W[0] * 0.160f ;	/* 控制周期0.16 */
    dgi[1] = mGyroData.Gi[1] + mGyroData.W[1] * 0.160f ;	/* 控制周期0.16 */

    /* 陀螺角度积分,限在(-180, 180)之间 */
    mGyroData.Gi[0] = ModPNHP(dgi[0], 180.0f) ;				/* 滚动角积分 = 上周期积分总值 + 本周期积分改变值 */
    mGyroData.Gi[1] = ModPNHP(dgi[1], 180.0f) ;			    /* 滚动角积分 = 上周期积分总值 + 本周期积分改变值 */

    return ;
}

/*  功能：选择参加定姿的陀螺 */
void GyroChoose(SGyroData *pGyroData)
{
	unint08 i ;									      		/* 循环用临时变量 */

	/* 确定参加工作陀螺的个数 */
	pGyroData->JoinTotal = 0 ;								/* 参加定姿的陀螺个数清零 */
	pGyroData->gyroStatus0 = 0 ;

	for ( i=0 ; i<9 ; i++ )									/* 9个陀螺进行判断 */
	{
		if (pGyroData->stateFlag[i] == TRUE)  				/* 如果陀螺状态正常 */
		{
			pGyroData->SignFlag[pGyroData->JoinTotal] = i ;	/* 统计参加定姿的陀螺螺序号 */
			pGyroData->JoinTotal++ ;							/* 统计参加定姿的陀螺个数 */
			pGyroData->gyroStatus0 = pGyroData->gyroStatus0 | (1 << i) ;
		}

	}

	return ;
}




/* 功能：计算陀螺相关矩阵 */
void CalculateGyroRs(SGyroData *pGyroData)
{
	unint08 i ;
 	unint08 j ;
	unint08 k ;
 	float32 Rgtrans[3][5] ;
 	float32 Rs[3][3] ;
	float32 RsInv[3][3] ;
 	float32 Rgtemp[5][3] ;

 	pGyroData->JoinTotal = MIN(pGyroData->JoinTotal, 5) ;

	if (pGyroData->gyroStatus0 != pGyroData->gyroStatus1)		/* 有陀螺切换 */
	{
		flgGryoCalc = TRUE ;								/* 置陀螺计算标志 */

		for ( j = 0 ; j < pGyroData->JoinTotal ; j++ )			/* 参加定姿的陀螺个数 */
		{
			k = pGyroData->SignFlag[j] ;						/* 按从小到大排列依次选5个，不足5个选余下的 */

			for ( i=0 ;  i<3 ; i++ )
			{
				Rgtemp[j][i] = VG[k][i] ;					/* n*3的安装阵R */
			}
		}

		for ( i = pGyroData->JoinTotal ; i<5 ; i++ )			/* 不用的（5-JoinTotal）维，清零 */
		{
			for ( j=0 ; j<3 ; j++ )
			{
				Rgtemp[i][j] = 0.0f;
			}
		}

		if (pGyroData->JoinTotal >= 3)						/* 若大于三个陀螺工作可以计算角速度 */
		{

			MatrixTran(&Rgtrans[0][0], &Rgtemp[0][0], 5, 3) ;					/* Rg->Rgtrans    		*/
			MatrixMulti(&Rs[0][0], &Rgtrans[0][0], &Rgtemp[0][0], 3, 5, 3) ;	/* R*RT->RS       		*/
			MatrixInv33F(&RsInv[0][0], &Rs[0][0]) ;								/* INV(RS)->RsInv 		*/
			MatrixMulti(&(pGyroData->Rtemp[0][0]), &RsInv[0][0], &Rgtrans[0][0], 3, 3, 5) ;	/* RsInv*Rgtrans->Rtemp */
		}

		pGyroData->gyroStatus1 = pGyroData->gyroStatus0 ;
	}

	return ;
}

/* 功能：计算陀螺三轴角度输出 */
void CalculateGyroDg( SGyroData *pGyroData )
{
 	unint08 j ;
	unint08 k ;
	float32 tmpwa[5] ;

	for (j = 0 ; j < 5 ; j++ )	                            /* 给临时数组赋值 */
	{
	     tmpwa[j] = 0 ; 									/* 赋值为0，使用时修改 */
    }
	for ( j=0 ; j < pGyroData->JoinTotal ; j++ )
	{
		k = pGyroData->SignFlag[j] ;							/* 所有参加诊断陀螺的序号 */
		tmpwa[j] = pGyroData->wa[k] ;						/* 取对应序号的模拟量测量值 */
	}

	if ( pGyroData->JoinTotal >= 3 )							/* 若大于三个陀螺工作可定姿 */
	{
		                                                    /* 算角速度 */
		MatrixMulti(&(pGyroData->W[0]), &(pGyroData->Rtemp[0][0]), &tmpwa[0], 3, 5, 1) ;

	}
	else
	{
		pGyroData->W[0] = 0.0f ;								/* 参加定姿的陀螺太少 */
		pGyroData->W[1] = 0.0f ;
		pGyroData->W[2] = 0.0f ;
	}

	return ;
}



/* 功能：定姿数据处理 */
void Inputproceed(void)
{
	unint08 flgSP ;											/* 硬口读入SP标志 */
    unint08 flgModetmp ;									/* 模式字 */

    flgModetmp = TR32_FLGMODE() ;							/* 方式字 */

	GyroProceed() ;											/* 陀螺数据处理 */
	
	if ( flgModetmp == SAM_CRUISE )     					/* 巡航方式 */
	{
		if ( mDSSData.flgSP == 1 )   						/* 太阳可见 */
		{
        	mAttitude.angle[0] = mDSSData.royaw ;			/* 滚动角用太敏 */
        	mAttitude.angle[1] = mDSSData.piyaw ;			/* 俯仰角用太敏 */

        	 												/* 将太敏读数替换当前积分值 */
       		mGyroData.Gi[0] = mDSSData.royaw ;				/* 滚动角陀螺积分  */
       		mGyroData.Gi[1] = mDSSData.piyaw ;				/* 俯仰角陀螺积分  */
		}
		else												/* 太阳不可见 */
		{
		    mAttitude.angle[0] = mGyroData.Gi[0] ;			/* 滚动角用陀螺积分 */
        	mAttitude.angle[1] = mGyroData.Gi[1] ;			/* 俯仰角用陀螺积分 */
		}
	}

	else    /* 其他模式 */
	{
		mAttitude.angle[0] = 0.0f ;							/* 滚动角清零 */
    	mAttitude.angle[1] = 0.0f ;							/* 俯仰角清零 */
	}


	mAttitude.rate[0] = mGyroData.W[0] ;					/* 滚动角速度用陀螺算出的滚动角速度 */
    mAttitude.rate[1] = mGyroData.W[1] ;					/* 俯仰角速度用陀螺算出的俯仰角速度 */
	mAttitude.rate[2] = mGyroData.W[2] ;					/* 偏航角速度用陀螺算出的偏航角速度 */


	return ;
}

/* 功能：控制器输入限幅 */
void LimitControllerInput(void)
{
	LimitCtrlAngleInput(&mAttitude, &mController[0], 0.8f);		/* 角度限幅 */

    LimitCtrlRateInput(&mAttitude, &mController[0], 1.2f);			/* 角速度限幅 */

    return ;
}

/* 功能：角度限幅 */
void LimitCtrlAngleInput(const SAttitude *pSA, SController *pSCtrl, const float32 max)
{
	/* 在进行控制器计算前,对输入信号进行限幅 */
    pSCtrl[0].Up = pSA->angle[0] ;				/* 角度减偏置量，偏置量为0  */
    pSCtrl[1].Up = pSA->angle[1] ;				/* 角度减偏置量，偏置量为0  */
    pSCtrl[2].Up = 0.0f ;						/* Z轴角度清零 */

	pSCtrl[0].Up = LimitFloat32(pSCtrl[0].Up, max) ;	/* 角度限幅8° */
    pSCtrl[1].Up = LimitFloat32(pSCtrl[1].Up, max) ;

	return;
}

/* 功能：角速度限幅 */
void LimitCtrlRateInput(const SAttitude *pSA, SController *pSCtrl, const float32 max)
{
	pSCtrl[0].Ud = pSA->rate[0] - TR32_BIAS_WXRO() ;	/* 角速度减偏置量 */
    pSCtrl[1].Ud = pSA->rate[1] - TR32_BIAS_WYPI() ;	/* 角速度减偏置量 */
    pSCtrl[2].Ud = pSA->rate[2] ;						/* Z轴角速度无偏置 */

    pSCtrl[0].Ud = LimitFloat32(pSCtrl[0].Ud, max) ;	/* 角速度限幅1.2° */
    pSCtrl[1].Ud = LimitFloat32(pSCtrl[1].Ud, max) ;
    pSCtrl[2].Ud = LimitFloat32(pSCtrl[2].Ud, max) ;

	return;
}

/* 功能：三轴控制器计算 */
void ThreeAxisController(void)
{
	/* 三轴控制器计算 */
    mController[0].fy = mController[0].Up * CTRL_PARAM_SAM[0].Kp + mController[0].Ud * CTRL_PARAM_SAM[0].Kd ;
    mController[1].fy = mController[1].Up * CTRL_PARAM_SAM[1].Kp + mController[1].Ud * CTRL_PARAM_SAM[1].Kd ;
    mController[2].fy = mController[2].Ud * CTRL_PARAM_SAM[2].Kd ;

	/* 控制器输出限幅,伪速率调制器输入,即控制器输出 */
    mModulator[0].u = LimitFloat32(mController[0].fy, 1.3f) ;	/* 伪速率状态量 */
    mModulator[1].u = LimitFloat32(mController[1].fy, 1.3f) ;	/* 伪速率状态量 */
    mModulator[2].u = LimitFloat32(mController[2].fy, 1.3f) ;	/* 伪速率状态量 */

    /* 调用伪速率调制器功能 */
    PseudoRateModulator(&mModulator[0], CTRL_PARAM_SAM[0].h1) ;
    PseudoRateModulator(&mModulator[1], CTRL_PARAM_SAM[1].h1) ;
    PseudoRateModulator(&mModulator[2], CTRL_PARAM_SAM[2].h1) ;

	/* 推力器组合控制逻辑 */
    ThrusterCtrlLogic() ;

	return ;
}

/* 功能：数字伪速率调制器 */
void PseudoRateModulator(SFratemodulator *pModulator, float32 h1)
{
	if ((pModulator->u - pModulator->r) > h1)					/* u(输入)-r（反馈信号）>h1 */
	{
		pModulator->Yp = 0x0 ;									/* 产生32ms正脉冲 */
		pModulator->Yn = 0xF ;
		pModulator->r = 0.9231f * pModulator->r + 0.07688f ;	/*  Y=1 */
	}
	else if ((pModulator->u - pModulator->r) < -h1)				/* u(输入)-r（反馈信号）<h1 */
	{
		pModulator->Yp = 0xF ;									/* 产生32ms负脉冲 */
		pModulator->Yn = 0x0 ;
		pModulator->r = 0.9231f * pModulator->r - 0.07688f ;	/* Y=-1  */
	}
	else														/* 其他 */
	{
		pModulator->Yp = 0x0 ;									/* 不喷 */
		pModulator->Yn = 0x0 ;
		pModulator->r = 0.9231f * pModulator->r ;				/* Y=0  */
	}

	return ;
}

/* 功能：推力器组合逻辑 */
void ThrusterCtrlLogic(void)
{

	if ( mModulator[0].Yp != 0)									/* 伪速率状态量 */
	{
		mThrDistribute.wPulse = mThrDistribute.wPulse | 0x04 ;	/* 软件喷气变量 */
	}

	if ( mModulator[0].Yn != 0)									/* 伪速率状态量 */
	{
		mThrDistribute.wPulse = mThrDistribute.wPulse | 0x08 ;	/* 软件喷气变量 */
	}

	if ( mModulator[1].Yp != 0)									/* 伪速率状态量 */
	{
		mThrDistribute.wPulse = mThrDistribute.wPulse | 0x10 ;	/* 软件喷气变量 */
	}

	if ( mModulator[1].Yn != 0)									/* 伪速率状态量 */
	{
		mThrDistribute.wPulse = mThrDistribute.wPulse | 0x20 ;	/* 软件喷气变量 */
	}

	if ( mModulator[2].Yp != 0)									/* 伪速率状态量 */
	{
		mThrDistribute.wPulse = mThrDistribute.wPulse | 0x40 ;	/* 软件喷气变量 */
	}

	if ( mModulator[2].Yn != 0)									/* 伪速率状态量 */
	{
		mThrDistribute.wPulse = mThrDistribute.wPulse | 0x80 ;	/* 软件喷气变量 */
	}

	return ;
}

/* 功能：根据健康字和电源状态字开关SSE */
void SwitchSS(void)
{
    /* A已开  */
    if (mDSSData.stateFlag_A == 1)
    {
        /* 开SSE备份/关SSE主份 */		
		ADDR_WRITE(0x8000,0x2);
    }
    else
    {
        /* 开SSE主份/关SSE备份 */		
		ADDR_WRITE(0x8000,0x1);
    }

    return ;
}

/* 功能：根据电源状态自主选择推力器分支 */
void ThrABAutoChoose(void)
{
    if ((mThrDistribute.stateFlag[0] = 1) &&
        (mThrDistribute.stateFlag[1] = 1))
    {
        /* AB分支都加电,则置为双分支 */
        mThrDistribute.flgABChoose = TBS_AB ;
    }
    else if ((mThrDistribute.stateFlag[0] = 0) &&
             (mThrDistribute.stateFlag[1] = 1))
    {
        mThrDistribute.flgABChoose = TBS_B ;
    }
    else
    {
        mThrDistribute.flgABChoose = TBS_A ;
    }

    return ;
}


/* 功能：太敏丢失判断 */
void SoftFaultJudgeSP(void)
{  

    if (mDSSData.flgSP == 0)     							/* SP = 0 太阳不可见*/
    {
    	mFWarning.countSPLost++ ;							/* 太阳不可见计数器加1 */
    	mFWarning.countSPSeen = 0 ;							/* 太阳临时不可见计数器清零  */
    }
    else
    {
    	if (mFWarning.countSPLost != 0)    					/* 太阳一次不可见 */
    	{
    		mFWarning.countSPSeen++ ;						/* 太阳临时不可见计数器自加 */
    	}

    	if (mFWarning.countSPSeen > 2)  					/* 太阳连续两次不可见 */
    	{
    		mFWarning.countSPLost = 0 ;						/* 太阳不可见计数器清零 */
    		mFWarning.countSPSeen = 0 ;						/* 太阳临时不可见计数器清零  */
    	}
    }

    /* 太阳丢失持续33750周期 */
    if (mFWarning.countSPLost > 33750)
    {
    	mFWarning.Wsp = TRUE ;
    	mFWarning.countSPLost = 0 ;
    	mFWarning.countSPset = 0 ;							/* 清切换太敏计数器 */
    }

    return ;
}

/* 功能: 太敏丢失处理 */
void SoftFaultProceedSP(void)
{
	mFWarning.countSPset++ ;								/* 切换太敏计数器计数来程控 */

    switch (mFWarning.countSPset)
    {

	    case 5:	    	
	    	
			SwitchSS() ;

			break ;

		case 10:

			mFWarning.CWsp = FALSE ;
			mFWarning.CWtf = FALSE ;						/* 切换SSE后转方式，阻尼方式不再判CWtf */
			mFWarning.countSPset = 0 ;						/* 切换太敏计数器 */
			mFWarning.Wsp = FALSE ;

			/* 重新进入阻尼 */
			TR32_FLGMODE_VALUE(SAM_DAMP) ;
			TR32_BIAS_WXRO_VALUE(0.0f) ;					/* 滚动偏置清零 */
			TR32_BIAS_WYPI_VALUE(0.0f) ;					/* 俯仰偏置清零 */
	        mController[0].Up = 0.0f ;						/* 清清控制量 */
		    mController[1].Up = 0.0f ;						/* 清清控制量 */
		    mController[2].Up = 0.0f ;						/* 清清控制量 */

	        countMode = 0 ;									/* 控制周期计数器 */
	        countPublic = 0 ;

			break ;

	    default:
	        break ;
	}

	return ;
}

/* 功能:限在(-divisor, divisor)之间 */
float32 ModPNHP(float32 x, float32 halfperiod)
{
    float32 period;                                         /* 周期 */
    float32 npp2;                                           /* 限幅后的返回值 */

    /* 计算周期值 */
    period = 2.0f * halfperiod;

    npp2 = x - floor((x + halfperiod) / period) * period;   /* 限幅并返回 */

    return npp2;
    }



/* 功能：停控判断 */
void NoctrlJudge()
{

    float32 fabsmax ;

    /* 姿态角速度有一个大于2度/秒 */
    fabsmax = TripleFabsMax( mAttitude.rate[0], mAttitude.rate[1], mAttitude.rate[2]) ;

    if (fabsmax > 2.0f)
    {
        mFWarning.countAV++;

        if (mFWarning.countAV > 300)
        {
        	mFWarning.Wav = TRUE ;

    	}
    }
	else if(mFWarning.countAV > 0)
	{
		mFWarning.countAV--;
	}
	else
	{
		nouse = nouse  ;
	}

	return ;
}

/* 功能:偏移二进制转换为浮点数 */
float32 DiviationToFloat(unint16 input, unint16 mask, unint16 offset, float32 LSB)
{
    float32 fresult ;		                                /* 局部变量 */

    fresult = ((siint16)((input & mask) - offset)) * LSB ;	/* LSB为最小当量 */

    return fresult ;
}

/* 功能:求三个单精度浮点数中绝对值最大的数 */
float32 TripleFabsMax(float32 fx1, float32 fy2, float32 fz3)
{
    float32 fabsfx1 ;			                            /* 参数1的绝对值 */
    float32 fabsfy2 ;			                            /* 参数2的绝对值 */
    float32 fabsfz3 ;			                            /* 参数3的绝对值 */
    float32 tmax ;				                            /* 最大值 */

    /* 默认为正 */
    fabsfx1 = fx1;                                          /* 赋初值1 */
    fabsfy2 = fy2;                                          /* 赋初值2 */
    fabsfz3 = fz3;                                          /* 赋初值3 */

    /* 取绝对值1 */
    if (fx1 < 0.0f)
    {
        fabsfx1 = -fx1;                                     /* 参数1为负 */
    }

    /* 取绝对值2 */
    if (fy2 < 0.0f)
    {
        fabsfy2 = -fy2;                                     /* 参数2为负 */
    }

    /* 取绝对值3 */
    if (fz3 < 0.0f)
    {
        fabsfz3 = -fz3;                                     /* 参数3为负 */
    }

    /* 求数1与数2绝对值的最大值 */
    if (fabsfx1 > fabsfy2)
    {
        tmax = fabsfx1 ;	                                /* 1绝对值大 */
    }
    else
    {
        tmax = fabsfy2 ;	                                /* 2绝对值大 */
    }

     /* 求数1数2最大值与数3绝对值的最大值 */
    if (fabsfz3 > tmax)
    {
        tmax = fabsfz3 ;	                                /* 3绝对值大 */
    }

    return tmax ;
}

/* 功能:单精度浮点数限幅,要求限幅的阀值fbound大于0 */
float32 LimitFloat32(float32 fin, float32 fbound)
{
    float32 fvalue ;

    if (fin > fbound)
    {
        fvalue = fbound ;
    }
    else if (fin < -fbound)
    {
        fvalue = -fbound ;
    }
    else
    {
        fvalue = fin ;
    }

    return fvalue ;
}

/* 功能:无符号8位整形数的三取二,并回写 */
unint08 Tr32Uint08(volatile unint08 *pA, volatile unint08  *pB, volatile unint08 *pC)
{
    unint08 uitemp1 ;
    unint08 uitemp2 ;
    unint08 uitemp3 ;
    unint08 uiresult ;

    if (((*pA) == (*pB)) && ((*pA) == (*pC)))
    {
        uiresult = (*pA) ;
    }
    else
    {
        uitemp1 = (*pA) & (*pB) ;
        uitemp2 = (*pA) & (*pC) ;
        uitemp3 = (*pB) & (*pC) ;
        uiresult = uitemp1 | uitemp2 | uitemp3 ;

        *pA = uiresult ;
        *pB = uiresult ;
        *pC = uiresult ;
    }

    return uiresult ;
}

/* 功能:无符号32位整形数的三取二,并回写 */
unint32 Tr32Uint(  volatile unint32  *pA, volatile unint32  *pB, volatile unint32 *pC)
{
    unint32 uitemp1 ;	                                    /* 1区的值 */
    unint32 uitemp2 ;	                                    /* 2区的值 */
    unint32 uitemp3 ;	                                    /* 3区的值 */
    unint32 uiresult ;	                                    /* 结果 */

     /* 三个数均相等 */
    if (((*pA) == (*pB)) && ((*pA) == (*pC)))               /* 置返回值,取任意一个返回 */
    {
        uiresult = (*pA) ;
    }
    else                                                    /* 不相等 */
    {
        /* 按位三取二 */
        uitemp1 = (*pA) & (*pB) ;		                    /* 两两相与 */
        uitemp2 = (*pA) & (*pC) ;		                    /* 两两相与 */
        uitemp3 = (*pB) & (*pC) ;		                    /* 两两相与 */
        uiresult = uitemp1 | uitemp2 | uitemp3 ;		    /* 结果相或 */

        /* 回写三区 */
        *pA = uiresult ;		                            /* 回写1区 */
        *pB = uiresult ;		                            /* 回写2区 */
        *pC = uiresult ;		                            /* 回写3区 */
    }

    return uiresult ;
}

/* 功能:单精度浮点数的三取二,并回写 */
float32 Tr32Float(volatile float32  *pA, volatile float32  *pB, volatile float32  *pC)
{
    UDTConvert f2ui1 ;
    UDTConvert f2ui2 ;
    UDTConvert f2ui3 ;

    unint32 uitemp1 ;
    unint32 uitemp2 ;
    unint32 uitemp3 ;

    UDTConvert ui2f ;

    f2ui1.flt32 = *pA ;
    f2ui2.flt32 = *pB ;
    f2ui3.flt32 = *pC ;

    uitemp1 = f2ui1.ui32 & f2ui2.ui32 ;
    uitemp2 = f2ui1.ui32 & f2ui3.ui32 ;
    uitemp3 = f2ui2.ui32 & f2ui3.ui32 ;
    ui2f.ui32 = uitemp1 | uitemp2 | uitemp3 ;

    *pA = ui2f.flt32 ;
    *pB = ui2f.flt32 ;
    *pC = ui2f.flt32 ;

    return ui2f.flt32 ;
}


/* 功能:延时 当量1us */
void Delay(unint16 delaytime)
{
    unint16 uidt ;

    for ( uidt=0 ; uidt<delaytime ; uidt++ )
    {
       ;
    }

    return ;
}

/* 功能： 矩阵/向量的转置,注意源和目标矩阵/向量不能是同一个 */
void MatrixTran(float32 *tran,
          const float32 *mat,
                unint08 nrow,
                unint08 ncol)
{
	/* 注意源和目标矩阵/向量不能是同一个 */
    unint08 i ;		/* 矩阵行循环变量 */
    unint08 j ;		/* 矩阵列循环变量 */

   /* tran:目标矩阵 */
   /* mat: 源矩阵 */
   /* nrow:矩阵行数 */
   /* ncol:矩阵列数 */

    for ( i=0 ; i<nrow ; i++ )                              /* 行循环 */
    {
        for ( j=0 ; j<ncol ; j++ )                          /* 列循环 */
        {
            *(tran + j * nrow + i) = *(mat + i * ncol + j) ;
        }
    }

    return ;
}

/* 功能：两个矩阵/向量相乘 */
void MatrixMulti(float32 *product,
                 const float32 *faciend,
                 const float32 *multiplier,
                 unint08 nrow,
                 unint08 nrc,
                 unint08 ncol)
{
    unint08 ir ;			                                /* 行循环变量 */
    unint08 jc ;			                                /* 列循环变量 */
    unint08 nk ;			                                /* 求积后做加个数 */
    unint08 index ;			                                /* 矩阵计算结果位置 */

    /* product:求和结果矩阵指针 */
    /* faciend:求和矩阵 */
    /* multiplier:被求和矩阵 */
    /* nrow:矩阵行数 */
    /* nrc:求积后做加个数 */
    /* ncol:矩阵列数 */

    for (ir=0 ; ir<nrow ; ir++)                             /* 行循环 */
    {
        for (jc=0 ; jc<ncol ; jc++)                         /* 列循环 */
        {
            index = ir * ncol + jc ;		                /* 矩阵计算结果位置 */

            product[index] = 0.0f ;			                /* 乘积结果默认取0 */

            for (nk=0 ; nk<nrc ; nk++)                      /* 求积后做加个数循环 */
            {
                product[index] = product[index] + faciend[ir * nrc + nk] * multiplier[nk * ncol + jc] ;
            }
        }
    }

    return ;
}

/***********************************************************************************************
功能：单精度3×3矩阵求逆
***********************************************************************************************/
unint08 MatrixInv33F(float32 *inv, const float32 *src)
{
    siint08 i;
    float32 rank;
    unint08 bAbleInv;   /* TRUE32:矩阵可逆 */

    /* inv:输出结果矩阵指针 */
    /* src:输如计算矩阵指针 */

    /* 默认不可逆 */
    bAbleInv = FALSE32;

    inv[0] = src[4] * src[8] - src[5] * src[7];             /* 第1行第1列 */
    inv[1] = src[2] * src[7] - src[1] * src[8];             /* 第1行第2列 */
    inv[2] = src[1] * src[5] - src[2] * src[4];             /* 第1行第3列 */
    inv[3] = src[5] * src[6] - src[3] * src[8];             /* 第2行第1列 */
    inv[4] = src[0] * src[8] - src[2] * src[6];             /* 第2行第2列 */
    inv[5] = src[2] * src[3] - src[0] * src[5];             /* 第2行第3列 */
    inv[6] = src[3] * src[7] - src[4] * src[6];             /* 第3行第1列 */
    inv[7] = src[1] * src[6] - src[0] * src[7];             /* 第3行第2列 */
    inv[8] = src[0] * src[4] - src[1] * src[3];             /* 第3行第3列 */

    /* 求矩阵的行列式值 */
    rank = src[0] * inv[0] + src[1] * inv[3] + src[2] * inv[6];


    if ((FLT32_ZERO < rank) || (rank < -FLT32_ZERO))         /* 不等于浮点数0 */
    {

        bAbleInv = TRUE32;                                   /* 矩阵可逆 */

        for (i=0; i<9; i++)                                  /* 行列式 */
        {
            inv[i] = inv[i] / rank;
        }
    }
    else
    {
        /* 矩阵不可逆时与原矩阵一致 */
        for (i=0; i<9; i++)
        {
            inv[i] = src[i];
        }
    }

    return bAbleInv;
}


/* 遥测处理 */
void TMProcess(void)
{
	unint32 tmpSate;
	unint16 chksum;
	unint08 flgModetmp1;
	unint32 i;
	unint08 flgModetmp1 ;
	unint08 pkv[32];    /* 遥测数据 */

	chksum = 0;

	flgModetmp1 = TR32_FLGMODE() ;				/* 三区读出方式字 */

	for(i = 0; i < 32; i++) 
	{
		pkv[i] = 0;
	}

	pkv[0] = 0xD0;		/* 打包包头 */
	pkv[1] = 0xC1;

	/* 打包星时 */
	pkv[2] = UI32_HIHI8(countSate);
	pkv[3] = UI32_HILO8(countSate);
	pkv[4] = UI32_LOHI8(countSate);
	pkv[5] = UI32_LOLO8(countSate);

	/* 打包模式字 */
	pkv[6] = flgModetmp1;

	/* 打包姿态角 */
	/* 滚动姿态角 */
	tmpSate = (unint32)(mAttitude.angle[0] * 100.0f);
	pkv[7] = UI32_HIHI8(tmpSate);
	pkv[8] = UI32_HILO8(tmpSate);
	pkv[9] = UI32_LOHI8(tmpSate);
	pkv[10] = UI32_LOLO8(tmpSate);

	/* 俯仰姿态角 */
	tmpSate = (unint32)(mAttitude.angle[1] * 100.0f);
	pkv[11] = UI32_HIHI8(tmpSate);
	pkv[12] = UI32_HILO8(tmpSate);
	pkv[13] = UI32_LOHI8(tmpSate);
	pkv[14] = UI32_LOLO8(tmpSate);

	/* 打包姿态角速度 */
	/* 滚动角速度 */
	tmpSate = (unint32)(mAttitude.rate[0] * 1000.0f);
	pkv[15] = UI32_HIHI8(tmpSate);
	pkv[16] = UI32_HILO8(tmpSate);
	pkv[17] = UI32_LOHI8(tmpSate);
	pkv[18] = UI32_LOLO8(tmpSate);

	/* 俯仰角速度 */
	tmpSate = (unint32)(mAttitude.rate[1] * 1000.0f);
	pkv[19] = UI32_HIHI8(tmpSate);
	pkv[20] = UI32_HILO8(tmpSate);
	pkv[21] = UI32_LOHI8(tmpSate);
	pkv[22] = UI32_LOLO8(tmpSate);

	/* 偏航角速度 */
	tmpSate = (unint32)(mAttitude.rate[2] * 1000.0f);
	pkv[23] = UI32_HIHI8(tmpSate);
	pkv[24] = UI32_HILO8(tmpSate);
	pkv[25] = UI32_LOHI8(tmpSate);
	pkv[26] = UI32_LOLO8(tmpSate);


	CheckCal16(30, &pkv[0], &chksum);

	/* 校验和打包 */
	pkv[30] = UI16_HI8(chksum);
	pkv[31] = UI16_LO8(chksum);


	SendUartData(&pkv[0], 32, 0x88DB);


	return;
}

/* 指令处理 */
void B_TcProcess(unint08* tcaData)
{
	unint08 chksum;
	unint08 i;

	if ((tcaData[0] == 0xE1) && (tcaData[1] == 0x00))					/* 包头正确 */
	{		
		CheckCal(3, &tcaData[0], &chksum);
	    if(tcaData[3] == chksum)
	    {
	    	/* 校验和正确 */
	    	if(tcaData[2] == 0)
	    	{
	    		TR32_FLGMODE_VALUE(SAM_DAMP) ;							/* 速率阻尼方式 */
	    	}
	    	else if(tcaData[2] == 1)
	    	{
	    		TR32_FLGMODE_VALUE(SAM_CRUISE) ;					    /* 进巡航模式 */
	    	}
	    	else
	    	{
	    		TR32_FLGMODE_VALUE(NOCTRL) ;					    	/* 进不控模式 */
	    	}
	    }
	}

	return;
}

/* 计算累加和 */
void CheckCal(const unint32 len, const unint08 *pkv, unint08 *chksum)
{
	unint32 i;
	chksum = 0;

	for(i=0; i<len; i++)
	{
	    chksum = chksum + pkv[i];
	}

	return;
}

void CheckCal16(const unint32 len, const unint08 *pkv, unint16 *chksum)
{
	unint32 i;
	chksum = 0;
	for(i=0; i<len; i++)
	{
	    chksum = chksum + pkv[i];
	}
	return;
}

/* 遥控主函数 */
void TcProcess(void)
{    
    unint08 tcaData[32];

    if (GetUartData(4, 0x88DA, &tcaData[0]) == 1) 
	{
		/* 本周期有指令数据 */		
		B_TcProcess(&tcaData[0]);          /* 指令处理 */		
	}
   	
    return;
}

/* 串口接收数据 */
unint32 GetUartData(const unint32 len, const unint32 addr, unint08 *data)
{
	unint32 fifoCnt;
	unint32 i;
	unint32 bSucc;

	bSucc = 0;
	fifoCnt = ADDR_READ(0x88D0);   /* 读取串口接收长度计数 */		/* QUERY(ZM) 这个地址哪里来的? */

	if (fifoCnt == len)
	{
		for (i = 0; i < len; i++)
		{
			data[i] = ADDR_READ(addr);
		}

		bSucc = 1;	
	}

	return bSucc;
}


/* 串口数据发送 */
void SendUartData(const unint08 *data, const unint32 len,  const unint32 addr)
{
	unint32 i;
	for (i = 0; i < len; i++)
	{
		ADDR_WRITE(addr, data[i]);
	}	
	return;
}