import pandas as pd
import numpy as np
import os


# ===================== 百分位映射规则 =====================
class ScoreTable:
    """百分位 → 赋分成绩 / 等级的映射表"""

    # 百分位区间 → 赋分成绩
    _SCORE_THRESHOLDS = [
        (2, 100), (5, 97), (9, 94), (14, 91), (20, 88),
        (27, 85), (34, 82), (41, 79), (48, 76), (55, 73),
        (61, 70), (67, 67), (73, 64), (79, 61), (85, 58),
        (90, 55), (94, 52), (97, 49), (98, 46), (99, 43),
    ]
    _DEFAULT_SCORE = 40

    # 百分位区间 → 等级
    _GRADE_THRESHOLDS = [
        (20, 'A'), (50, 'B'), (90, 'C'),
    ]
    _DEFAULT_GRADE = 'D'

    @classmethod
    def get_score(cls, percentile: float) -> int:
        """根据排名百分比返回赋分成绩"""
        for threshold, score in cls._SCORE_THRESHOLDS:
            if percentile <= threshold:
                return score
        return cls._DEFAULT_SCORE

    @classmethod
    def get_grade(cls, percentile: float) -> str:
        """根据排名百分比返回等级"""
        for threshold, grade in cls._GRADE_THRESHOLDS:
            if percentile <= threshold:
                return grade
        return cls._DEFAULT_GRADE


# ===================== 科目处理器 =====================
class SubjectProcessor:
    """
    单科成绩处理器：计算排名、排名百分比、赋分/等级，并输出 Excel。

    is_main_subject=True  → 主科（语数英），只算等级，不赋分
    is_main_subject=False → 选科（物化生政史地），同时赋分并算等级
    """

    def __init__(self, name: str, is_main_subject: bool = False):
        self.name = name
        self.is_main_subject = is_main_subject

    def process(self, students: pd.DataFrame) -> pd.DataFrame:
        """对学生数据做单科处理，返回结果 DataFrame"""
        df = students[students[self.name].notna()][['序号', '姓名', self.name]].copy()
        total = len(df)

        df['成绩排名'] = df[self.name].rank(method='min', ascending=False).astype(int)
        df['排名百分比'] = (df['成绩排名'] / total * 100).round(2)
        df['分数等级'] = df['排名百分比'].apply(ScoreTable.get_grade)

        if not self.is_main_subject:
            df['赋分成绩'] = df['排名百分比'].apply(ScoreTable.get_score)
            output_cols = ['序号', '姓名', self.name, '成绩排名', '赋分成绩', '分数等级']
        else:
            output_cols = ['序号', '姓名', self.name, '成绩排名', '分数等级']

        return df.sort_values('成绩排名')[output_cols]

    def save(self, df: pd.DataFrame):
        """将处理结果保存为 Excel 文件"""
        filename = f'{self.name}学生赋分结果.xlsx'
        df.to_excel(filename, index=False)
        print(f"已生成：{filename}")

    def run(self, students: pd.DataFrame) -> pd.DataFrame:
        """处理并保存，同时返回结果供汇总使用"""
        selected = students[students[self.name].notna()]
        print(f"选择了{self.name}的学生总数: {len(selected)}")
        result = self.process(students)
        self.save(result)
        return result


# ===================== 汇总表生成器 =====================
class SummaryGenerator:
    """根据各科处理结果，生成学生成绩汇总表"""

    MAIN_SUBJECTS = ['语文', '数学', '英语']
    OPTIONAL_SUBJECTS = ['物理', '化学', '生物', '地理', '历史', '政治']

    def __init__(self, students: pd.DataFrame):
        self.students = students
        self.result_df = self._build_base()

    def _build_base(self) -> pd.DataFrame:
        """构建基础表（序号、姓名、考号、班级）"""
        base = self.students[['序号', '姓名']].copy()
        for col in ['考号', '班级']:
            base[col] = self.students[col] if col in self.students.columns else np.nan
        return base

    def _has_subject(self, name: str) -> bool:
        return name in self.students.columns and len(self.students[self.students[name].notna()]) > 0

    def add_subject_columns(self, name: str, is_main: bool):
        """将某科目的成绩/等级填入汇总表"""
        if name not in self.students.columns:
            print(f"警告: 数据表中没有'{name}'列")
            self._fill_nan(name, is_main)
            return
        if not self._has_subject(name):
            print(f"警告: 没有学生选择{name}科目")
            self._fill_nan(name, is_main)
            return

        proc = SubjectProcessor(name, is_main_subject=is_main)
        sub_df = proc.process(self.students)

        if is_main:
            col_score = f'{name}成绩'
            self.result_df[col_score] = np.nan
            for _, row in sub_df.iterrows():
                mask = self.result_df['序号'] == row['序号']
                self.result_df.loc[mask, col_score] = row[name]
        else:
            col_score = f'{name}赋分后成绩'
            self.result_df[col_score] = np.nan
            for _, row in sub_df.iterrows():
                mask = self.result_df['序号'] == row['序号']
                self.result_df.loc[mask, col_score] = row['赋分成绩']

        col_grade = f'{name}等级'
        self.result_df[col_grade] = None  # object dtype，避免往 float 列塞字符串的警告
        for _, row in sub_df.iterrows():
            mask = self.result_df['序号'] == row['序号']
            self.result_df.loc[mask, col_grade] = row['分数等级']

    def _fill_nan(self, name: str, is_main: bool):
        """科目数据缺失时填充 NaN"""
        if is_main:
            self.result_df[f'{name}成绩'] = np.nan
        else:
            self.result_df[f'{name}赋分后成绩'] = np.nan
        self.result_df[f'{name}等级'] = None

    def _compute_total_score(self):
        """计算六科总分"""
        score_cols = ['语文成绩', '数学成绩', '英语成绩']
        score_cols += [f'{s}赋分后成绩' for s in self.OPTIONAL_SUBJECTS]
        existing = [c for c in score_cols if c in self.result_df.columns]
        self.result_df['六科总分'] = sum(
            self.result_df[c].fillna(0) for c in existing
        )

    def _compute_total_grade(self):
        """根据六科总分排名计算总等级"""
        scored = self.result_df[self.result_df['六科总分'] > 0].copy()
        if len(scored) == 0:
            self.result_df['六科总等级'] = None
            return
        scored['总分排名'] = scored['六科总分'].rank(method='min', ascending=False).astype(int)
        scored['总分排名百分比'] = (scored['总分排名'] / len(scored) * 100).round(2)
        scored['六科总等级'] = scored['总分排名百分比'].apply(ScoreTable.get_grade)
        self.result_df['六科总等级'] = None
        for _, row in scored.iterrows():
            mask = self.result_df['序号'] == row['序号']
            self.result_df.loc[mask, '六科总等级'] = row['六科总等级']

    def _reorder_columns(self):
        """调整列顺序"""
        order = ['序号', '姓名', '考号', '班级']
        for s in self.MAIN_SUBJECTS:
            order.extend([f'{s}成绩', f'{s}等级'])
        for s in self.OPTIONAL_SUBJECTS:
            order.extend([f'{s}赋分后成绩', f'{s}等级'])
        order.extend(['六科总分', '六科总等级'])
        self.result_df = self.result_df[[c for c in order if c in self.result_df.columns]]

    def generate(self):
        """主流程：生成汇总表"""
        print("\n开始生成汇总表...")
        for s in self.MAIN_SUBJECTS:
            self.add_subject_columns(s, is_main=True)
        for s in self.OPTIONAL_SUBJECTS:
            self.add_subject_columns(s, is_main=False)
        self._compute_total_score()
        self._compute_total_grade()
        self._reorder_columns()

    def save(self):
        filename = '学生成绩汇总表.xlsx'
        self.result_df.to_excel(filename, index=False)
        print(f"已生成：{filename}")


# ===================== 系统入口 =====================
class ScoreSystem:
    """赋分系统主控类：读取数据 → 逐科处理 → 生成汇总"""

    MAIN_SUBJECTS = ['语文', '数学', '英语']
    OPTIONAL_SUBJECTS = ['物理', '化学', '生物', '地理', '历史', '政治']

    def __init__(self, file_path: str = 'input.xlsx'):
        self.file_path = file_path
        self.students: pd.DataFrame = None

    def load(self):
        """读取成绩表"""
        if not os.path.exists(self.file_path):
            print("错误：当前文件夹未找到input.xlsx文件！")
            print("请将成绩表重命名为input.xlsx，和本程序放在同一文件夹")
            input("按回车键退出...")
            exit()
        self.students = pd.read_excel(self.file_path)

    def process_subjects(self):
        """逐科处理并输出单科结果"""
        for name in self.MAIN_SUBJECTS:
            if name in self.students.columns:
                SubjectProcessor(name, is_main_subject=True).run(self.students)
        for name in self.OPTIONAL_SUBJECTS:
            if name in self.students.columns:
                SubjectProcessor(name, is_main_subject=False).run(self.students)

    def generate_summary(self):
        """生成汇总表"""
        gen = SummaryGenerator(self.students)
        gen.generate()
        gen.save()

    def run(self):
        """一键执行全流程"""
        self.load()
        self.process_subjects()
        self.generate_summary()
        print("\n===== 所有文件生成完成！=====")
        input("按回车键退出...")


# ===================== 程序入口 =====================
if __name__ == '__main__':
    ScoreSystem().run()
