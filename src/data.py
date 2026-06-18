import json
import numpy as np
import pandas as pd
from dataclasses import dataclass,asdict
from scipy.interpolate import  CubicSpline
from functools import total_ordering
from numpy.typing import NDArray
from pandas import Series
from utils import resource_path

class B_matrix(np.ndarray):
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
    def __new__(cls, value:float|None,interval:list[float],reverse:bool = None)->"V_membership":
        obj = np.array( [1.,0.,0.,0.] ).view(cls)
        if value is None:
            return obj
        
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
        for i in range(4):
            if self[i] < other[i]:
                return True
            elif self[i] > other[i]:
                return False
        return False
    
    def __eq__(self, other):
        return np.allclose(self,other)


@dataclass
class CPSC_Data:
    pip_d:float|None
    c_type:str|None
    c_rg:float|None
    c_p:float|None
    c_y:float|None
    cp_exist:str|None
    cp_value:float|None
    soil_n:float|None
    soil_rho:float|None
    p_move_ir:float|None
    p_move_noir:float|None
    dc_stray:float|None
    ac_stray:float|None
    drainage:str|None

    def __post_init__(self):
        error_text=self.validate()
        if error_text:
            raise ValueError(error_text)

    def validate(self):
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
        
    # @staticmethod
    # def _vertical_calculate(x:float|int|None,v:NDArray[np.float64]|list[float|int]|Series[float],reverse:bool=False)->NDArray[np.float64]:
    #     """计算隶属向量,越大越安全的参数需最后反转"""
    #     if x is None:
    #         x = 0.0 if reverse else 10000.0
    #     mu:NDArray[np.float64]=np.array([0.0,0.0,0.0,0.0])
    #     u:NDArray[np.float64]=np.array([
    #         (v[0]+v[1])/2,
    #         (v[1]+v[2])/2,
    #     ])
      
    #     if x<=v[0]:
    #         mu[0]=1
    #     elif x<=u[0] and x>v[0]:
    #         mu[0]=(x-u[0])/(v[0]-u[0])
    #     else:
    #         mu[0]=0

    #     if x>=v[0] and x<=u[0]:
    #         mu[1]=(x-v[0])/(u[0]-v[0])
    #     elif u[0]<x and x<=u[1]:
    #         mu[1]=(x-u[1])/(u[0]-u[1])
    #     else:
    #         mu[1]=0

    #     if u[0]<=x and x<=u[1]:
    #         mu[2]=(x-u[0])/(u[1]-u[0])
    #     elif u[1]<x and x<=v[2]:
    #         mu[2]=(x-v[2])/(u[1]-v[2])
    #     else:
    #         mu[2]=0

    #     if u[1]<=x and x<=v[2]:
    #         mu[3]=(x-u[1])/(v[2]-u[1])
    #     elif x>v[2]:
    #         mu[3]=1
    #     else:
    #         mu[3]=0
    #     if reverse==True:
    #         mu=np.flip(mu)
    #     return mu
    
    def calculate(self)->tuple[NDArray[np.float64],float,dict[str,float|str|None]]:
        """计算隶属矩阵和最终得分"""
        with open(resource_path("19285-2026.json"),encoding="UTF-8") as f:
            CONFIG=json.load(f)
        
        #   防腐层隶属向量计算
        d = self.pip_d if self.pip_d else 0.0
        y_input = self.c_y if self.c_y else 0.0
        p_input = self.c_p if self.c_p else 0.0
        rg_input = self.c_rg if self.c_rg else 150.0
        
        c_type = self.c_type
        
        coating_rg = V_membership( rg_input,CONFIG[f"{c_type}Rg值区间"],True ) 
        coating_p = V_membership(p_input,CONFIG[f"{c_type}P值区间"])
        
        df=pd.DataFrame(CONFIG[f"{c_type}Y值区间"])
        col=df.columns.to_list()
        d_x=[float(t) for t in col]

        if d<=min(d_x):
            coating_y = V_membership(y_input,CONFIG[f"{c_type}Y值区间"][str(int(min(d_x)))]) 
        elif d>=max(d_x):
            coating_y = V_membership(y_input,CONFIG[f"{c_type}Y值区间"][str(int(max(d_x)))]) 
        else:
            df["inter"]=df.apply(self._interpolate,axis=1,x=d_x,x_new=d)
            coating_y = V_membership(y_input,df["inter"]) 

        v_coat = min( coating_rg,coating_p,coating_y )
        
        #   阴极保护隶属向量计算
        cp_input=0.01*self.cp_value if self.cp_value and self.cp_exist=='有阴保' else 0.0
        v_cp= V_membership(cp_input,CONFIG["阴极保护区间"],True)
        
        #   土壤腐蚀性隶属向量计算
        soil_input=self.soil_n
        v_soil= V_membership(soil_input,CONFIG["土壤腐蚀性区间"])

        #   杂散电流隶属向量计算
        cp_exist=self.cp_exist
        stray_input=0.01*self.dc_stray if self.dc_stray else 0.0
        stray_input_ac=self.ac_stray if self.ac_stray else 0.0
        soil_rho =  self.soil_rho if self.soil_rho else 0.0
        p_move_ir = self.p_move_ir if self.p_move_ir else 0.0
        if self.dc_stray or self.ac_stray:
            v_stable = np.array( [1.0,0.0,0.0,0.0] )
        elif cp_exist == '有阴保':
            v_stable = np.array( [1.0,0.0,0.0,0.0] if abs(1.0-cp_input)<1e-9 and not self.dc_stray and not self.ac_stray else [0.0,0.0,0.0,1.0])
        elif self.p_move_noir:
            v_stable = np.array( [1.0,0.0,0.0,0.0] if self.p_move_noir<=20.0 else [0.0,0.0,0.0,1.0] )
        elif soil_rho > 200.0:
            v_stable = np.array( [1.0,0.0,0.0,0.0] if p_move_ir<=300.0 else [0.0,0.0,0.0,1.0] )
        elif soil_rho < 15.0:
            v_stable = np.array( [1.0,0.0,0.0,0.0] if p_move_ir<=20.0 else [0.0,0.0,0.0,1.0] )
        else:
            v_stable = np.array( [1.0,0.0,0.0,0.0] if p_move_ir<=1.5*soil_rho else [0.0,0.0,0.0,1.0] )
        v_dc = V_membership(stray_input,CONFIG[f"直流干扰区间-{cp_exist}"])
        v_ac = V_membership(stray_input_ac,CONFIG["交流干扰区间"])
        v_stray = min( v_dc,v_ac,v_stable )

        #   排流隶属向量
        v_dra = np.array([1.0,0.0,0.0,0.0] if self.drainage == '有效' else [0.0,0.0,0.0,1.0]) 

        v_w:NDArray[np.float64]=np.array([0.402,0.269,0.099,0.066,0.163])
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
    
    # @staticmethod
    # def _compare(*vs:NDArray[np.float64])->NDArray[np.float64]:
    #     """比较隶属向量，返回最小值"""
    #     min_v:NDArray[np.float64]=np.array([1.0,0.0,0.0,0.0])
    #     for v in vs:
    #         for i in range(4):
    #             if v[i]<min_v[i]:
    #                 min_v=v
    #                 break
    #             elif v[i]>min_v[i]:
    #                 break
    #     return min_v
    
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
