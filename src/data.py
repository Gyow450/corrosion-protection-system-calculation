import json
import numpy as np
import pandas as pd
from dataclasses import dataclass,asdict
from scipy.interpolate import  CubicSpline
from functools import total_ordering
from numpy.typing import NDArray
from utils import resource_path

class B_matrix(np.ndarray):
    """相关矩阵类"""
    def __new__(cls, data:None|NDArray[np.float64] = None)->"B_matrix":
        obj = np.ones((5,5),dtype=np.float64).view(cls)

        if data is not None:
            arr = np.asarray(data, dtype=np.float64)
            if arr.shape != (5, 5):
                raise ValueError(f"优先度矩阵要求 shape=(5,5)，收到 {arr.shape}")
            # 以上三角（不含对角线）为准，强制下三角为倒数
            for i in range(5):
                for j in range(i + 1, 5):
                    v = float(arr[i, j])
                    if v == 0:
                        raise ZeroDivisionError(f"({i},{j}) 不能为 0，否则倒数无意义")
                    np.ndarray.__setitem__(obj, (i, j), v)
                    np.ndarray.__setitem__(obj, (j, i), 1.0 / v)
        return obj

@total_ordering
class V_membership(np.ndarray):
    """隶属向量类，即长度为4的向量，由取变量：值、区间、是否反转"""
    def __new__(cls, value:float|None = None,interval:list[float]|pd.Series[float]|NDArray[np.float64] |None= None,reverse:bool = False)->"V_membership":
        obj = np.array( [1.,0.,0.,0.] ).view(cls)
        if value is None:
            if not reverse:
                return obj
            else:
                return np.flip(obj).view(cls)
        
        u:NDArray[np.float64]=np.array([
            (interval[0]+interval[1])/2,
            (interval[1]+interval[2])/2,
        ])
      
        if value<=interval[0]:
            obj[0]=1
        elif value<=u[0] and value>interval[0]:
            obj[0]=(value-u[0])/(interval[0]-u[0])
        else:
            obj[0]=0

        if value>=interval[0] and value<=u[0]:
            obj[1]=(value-interval[0])/(u[0]-interval[0])
        elif u[0]<value and value<=u[1]:
            obj[1]=(value-u[1])/(u[0]-u[1])
        else:
            obj[1]=0

        if u[0]<=value and value<=u[1]:
            obj[2]=(value-u[0])/(u[1]-u[0])
        elif u[1]<value and value<=interval[2]:
            obj[2]=(value-interval[2])/(u[1]-interval[2])
        else:
            obj[2]=0

        if u[1]<=value and value<=interval[2]:
            obj[3]=(value-u[1])/(interval[2]-u[1])
        elif value>interval[2]:
            obj[3]=1
        else:
            obj[3]=0
        if reverse==True:
            obj=np.flip(obj)
        return obj
    
    def __lt__(self,other:'V_membership')->bool:
        return tuple(self) < tuple (other)
    
    def __eq__(self, other):
        return np.allclose(self,other)


@dataclass
class CPSC_Data:
    """全体参数类"""
    pip_d:float|None = None
    c_type:str|None = None
    c_rg:float|None = None
    c_p:float|None = None
    c_y:float|None = None
    cp_exist:str|None = None
    cp_value:float|None = None
    soil_n:float|None = None
    soil_rho:float|None = None
    p_move_ir:float|None = None
    p_move_noir:float|None = None
    dc_stray:float|None = None
    ac_stray:float|None = None
    drainage:str|None = None

    def __post_init__(self):
        error_text=self._validate()
        if error_text:
            raise ValueError(error_text)

    def _validate(self):
        errors = []
        if not (self.pip_d and self.c_type):
            errors.append("缺少管径,防腐层类型")
        if not (self.c_rg or self.c_p or self.c_y):
            errors.append("缺少外防腐层评价")
        if not self.dc_stray and not self.ac_stray:
            if self.cp_exist == "无阴保" and not self.p_move_noir and not (self.soil_rho and self.p_move_ir):
                errors.append("缺少杂散电流评价")
        if not self.cp_exist:
            errors.append("缺少是否有阴极保护")
        if not self.cp_value and self.cp_exist == "有阴保":
            errors.append("缺少阴极保护率")
        if not self.soil_n:
            errors.append("缺少土壤腐蚀性得分")
        if not self.drainage:
            errors.append("缺少排流评价")
        return "；".join(errors)
    
    @classmethod
    def alias_name_trans(cls,reverse=False)->dict[str,str]:
        """字段名：别名构成的字典，或相反"""
        mapping_table:list[tuple[str,str]]=[
            ('pip_d','管径（mm）'),
            ('c_type','防腐层类型'),
            ('c_rg','防腐层绝缘电阻率Rg值（kΩ·㎡）'),
            ('c_p','防腐层破损点密度P值（处/100m）'),
            ('c_y','防腐层电流衰减率Y值（dB/m）'),
            ('cp_value','阴极保护率'),
            ('cp_exist','是否建设有阴极保护'),
            ('dc_stray','阴保管道电位正于要求的比例或无阴保管道正于自然电位20mV的比例'),
            ('ac_stray','交流电流密度'),
            ('soil_n','土壤腐蚀性评价N值'),
            ('soil_rho','土壤电阻率（Ω·m）'),
            ('p_move_ir','含IR降的电位正向偏移（mV）'),
            ('p_move_noir','无IR降的电位正向偏移（mV）'),
            ('drainage','排流效果'),
        ]
        if reverse:
            return {v: k for k, v in mapping_table}
        else:
            return dict(mapping_table)
        
    def calculate(self)->tuple[NDArray[np.float64],float,dict[str,float|str|None]]:
        """计算隶属矩阵和最终得分"""
        with open(resource_path("19285-2026.json"),encoding="UTF-8") as f:
            CONFIG=json.load(f)
        
        #   1.防腐层隶属向量计算
        
            #   Rg值、P值计算
        coating_rg = V_membership( self.c_rg,CONFIG[f"{self.c_type}Rg值区间"],True ) 
        coating_p = V_membership( self.c_p,CONFIG[f"{self.c_type}P值区间"] )
            #   Y值计算
        df=pd.DataFrame(CONFIG[f"{self.c_type}Y值区间"])
        col=df.columns.to_list()
        pip_d_list=[float(t) for t in col]
        if self.pip_d is None:
            coating_y = V_membership() 
        elif self.pip_d<=min(pip_d_list):
            coating_y = V_membership( self.c_y,CONFIG[f"{self.c_type}Y值区间"][str(int(min(pip_d_list)))] ) 
        elif self.pip_d>=max(pip_d_list):
            coating_y = V_membership( self.c_y,CONFIG[f"{self.c_type}Y值区间"][str(int(max(pip_d_list)))] ) 
        else:
            #   做插值计算
            df["inter"]=df.apply(self._interpolate,axis=1,x=pip_d_list,x_new=self.pip_d )
            coating_y = V_membership( self.c_y,df["inter"]) 
            #   对比取最小向量
        v_coat = min( coating_rg,coating_p,coating_y )
        
        #   2.阴极保护隶属向量计算
        v_cp= V_membership(self.cp_value,CONFIG["阴极保护区间"],True)
        
        #   3.土壤腐蚀性隶属向量计算
        v_soil= V_membership( self.soil_n, CONFIG["土壤腐蚀性区间"] )

        #   4.杂散电流隶属向量计算
        if self.dc_stray or self.ac_stray:  #   存在动态干扰时，稳态干扰直接取无
            v_stable = V_membership()
        elif self.cp_exist == '有阴保':          #   不存在动态干扰，且阴保全部有效，稳态干扰取无，否则取最大
            v_stable = V_membership() if not abs(self.cp_value-1.0)<1e-5  else V_membership(reverse = True)
        elif self.p_move_noir:              #   无阴保，以无IR降电位偏移评定
            v_stable = V_membership() if self.p_move_noir<=20.0 else V_membership(reverse = True)
        elif self.soil_rho > 200.0:              #   以含IR降电位偏移评定
            v_stable = V_membership() if self.p_move_ir<=300.0 else V_membership(reverse = True) 
        elif self.soil_rho < 15.0:
            v_stable = V_membership() if self.p_move_ir<=20.0 else V_membership(reverse = True)
        else:
            v_stable = V_membership() if self.p_move_ir<=1.5*self.soil_rho else V_membership(reverse = True)
        v_dc = V_membership(self.dc_stray,CONFIG[f"直流干扰区间-{self.cp_exist}"])
        v_ac = V_membership(self.ac_stray,CONFIG["交流干扰区间"])
            #   对比取最小
        v_stray = min( v_dc,v_ac,v_stable )

        #   5.排流隶属向量
        v_dra = V_membership() if self.drainage == '有效' else V_membership( reverse = True)

        v_w:NDArray[np.float64]=np.array([0.402,0.269,0.099,0.066,0.163])   #   优先度矩阵的特征向量
        R_matrix=np.array(
            [
                v_coat,
                v_cp,
                v_soil,
                v_stray,
                v_dra
            ]
        )
        R_matrix:NDArray[np.float64]=np.where(np.abs(R_matrix)<1e-5,0.0,R_matrix)
        v_a=v_w@R_matrix
        c_h=np.array([100,89,79,69])
        c_m=np.array([95,85,75,65])
        c_l=np.array([90,80,70,60])
        s_h=np.sum(v_a*c_h)/np.sum(v_a)
        s_m=np.sum(v_a*c_m)/np.sum(v_a)
        s_l=np.sum(v_a*c_l)/np.sum(v_a)
        s_=(s_h+s_m+s_l)/3.00

        return (R_matrix,s_,asdict(self))
    
    
    @staticmethod
    def _interpolate(y:pd.Series,x:NDArray[np.float64]|list[float],x_new:float)->float:
        """插值计算"""
        # 创建三次样条插值对象
        cs = CubicSpline(np.array(x), y.to_numpy())
        # 计算新的y值
        y_new = cs(x_new)
        return y_new
    
    @classmethod
    def c_calcuulate(cls,data:dict)->str|tuple[NDArray[np.float64],float,dict[str,float|str|None]]:
        """通过类名调用时，验证失败则返回字符串"""
        try:
            instance = cls(**data)
            return instance.calculate()
        except ValueError as e:
            return str(e)

