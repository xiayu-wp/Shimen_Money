import streamlit as st
import pandas as pd
import os
import plotly.express as px  # <--- 新加这一行，用来画高级图import plotly.express as px  # <--- 新加这一行，用来画高级图
from datetime import datetime

# --- 1. 美颜设置 (必须放在第一行) ---
# 给网页标签栏加个可爱的小图标，layout="wide" 让页面变宽更气派
st.set_page_config(page_title="师门小管家", page_icon="🐑", layout="centered")

# --- 2. 准备工作 ---
file_name = 'shimen_expenses.csv'
img_folder = 'fapiao_images'  # 给发票图片起个文件夹名字

# 如果文件夹不存在，就自动建一个 (这就叫“防呆设计”)
if not os.path.exists(img_folder):
    os.makedirs(img_folder)

# 如果账本文件不存在，就创建一个空的
if not os.path.exists(file_name):
    df = pd.DataFrame(columns=["日期", "谁出的钱", "项目", "金额", "备注", "图片路径"])
    df.to_csv(file_name, index=False)

# --- 3. 侧边栏：记账区 ---
st.sidebar.header("📝 记一笔")

with st.sidebar.form("expense_form"):
    # [修改点1] 变成手动输入名字
    person = st.text_input("谁出的钱", placeholder="例如：大师兄")
    date = st.date_input("日期", datetime.now())
    item = st.text_input("消费项目", placeholder="例如：请客吃饭")
    amount = st.number_input("金额 (元)", min_value=0.0, step=0.01)
    note = st.text_area("备注 (可选)")

    # 上传图片
    uploaded_file = st.file_uploader("上传发票/小票", type=['png', 'jpg', 'jpeg'])

    submitted = st.form_submit_button("✅ 确认记账")

    if submitted:
        # [修改点2] 保存图片到硬盘
        img_path = ""  # 默认是空的
        if uploaded_file is not None:
            # 拼出一个完整的文件路径，比如: fapiao_images/invoice1.jpg
            save_path = os.path.join(img_folder, uploaded_file.name)
            with open(save_path, "wb") as f:
                f.write(uploaded_file.getbuffer())
            img_path = save_path  # 记住这个路径，存到账本里
            st.sidebar.success(f"图片已保存！")

        # 存数据
        new_data = pd.DataFrame({
            "日期": [date],
            "谁出的钱": [person],
            "项目": [item],
            "金额": [amount],
            "备注": [note],
            "图片路径": [img_path]  # 把图片在哪里也记下来
        })
        new_data.to_csv(file_name, mode='a', header=False, index=False)
        st.success("记账成功！刷新一下就能看到啦~")

# --- 4. 主界面：查账区 (升级版：双选项卡) ---
st.title("🐑 师门小管家")


# 1. 准备数据
if os.path.exists(file_name):
    df = pd.read_csv(file_name)
    # 转换日期格式，防止报错
    df["日期"] = pd.to_datetime(df["日期"])
else:
    # 防止没有文件时报错
    df = pd.DataFrame(columns=["日期", "谁出的钱", "项目", "金额", "备注", "图片路径"])

# 2. 创建两个选项卡
tab1, tab2 = st.tabs(["📊 查账概览", "✏️ 账本管理 (可修改)"])

# === 选项卡 1：只看不改，带筛选和图表 ===
with tab1:
    # --- 之前做好的按月筛选功能 ---
    month_list = df["日期"].dt.strftime('%Y-%m').unique()
    month_list = sorted(month_list, reverse=True)

    col1, col2 = st.columns([1, 2])
    with col1:
        if len(month_list) > 0:
            selected_month = st.selectbox("📅 选择月份", month_list)
            # 筛选数据
            df_display = df[df["日期"].dt.strftime('%Y-%m') == selected_month]
        else:
            selected_month = None
            df_display = df
            st.info("还没有数据哦~")

    with col2:
        if not df_display.empty:
            # 算出三个关键数据
            total_spent = df_display["金额"].sum()
            avg_spent = df_display["金额"].mean()
            count = len(df_display)

            # 在这里再分三列，显示三个指标卡片
            m1, m2, m3 = st.columns(3)

            # delta_color="off" 是为了不显示红绿箭头（适合中性数据）
            m1.metric("💰 总支出", f"¥ {total_spent:,.2f}")
            m2.metric("🧾 记账笔数", f"{count} 笔")
            m3.metric("📏 平均每笔", f"¥ {avg_spent:,.2f}")
        else:
            st.empty()  # 如果没数据，这就留白

    # 展示图表
        # 展示图表 (高级版 - 带颜色)
        if not df_display.empty:
            st.caption("👇 大家的花费比例 (把鼠标移上去看看！)")

            # 1. 整理数据
            chart_data = df_display.groupby("谁出的钱")["金额"].sum().reset_index()

            # 2. 画图：这里加了 color_discrete_sequence 参数来修改颜色
            fig = px.bar(chart_data, x="谁出的钱", y="金额", color="谁出的钱",
                         title="各成员垫付金额统计", text_auto=True,
                         # 👇 下面这行就是控制颜色的关键！
                         color_discrete_sequence=['#E69A8D', '#F2EBE5', '#5F4B32'])

            # 3. 显示出来
            st.plotly_chart(fig, use_container_width=True)

# === 选项卡 2：Excel 模式，可以随意修改 ===
with tab2:
    st.markdown("### ✏️ Excel 编辑模式")
    st.info("💡 提示：在这里双击单元格就能修改，改完记得点下面的保存按钮！")

    # [核心功能] data_editor
    # num_rows="dynamic" 让你可以直接在表格最下面添加新行，或者选中行按 Delete 删除
    # [核心功能] data_editor 精修版
    edited_df = st.data_editor(
        df,
        num_rows="dynamic",
        use_container_width=True,
        key="editor",
        # 👇 这里是新加的化妆包！
        column_config={
            "金额": st.column_config.ProgressColumn(
                "金额 (可视条)",  # 列的名字
                help="显示消费金额的大小",  # 鼠标放上去的提示
                format="¥%.2f",  # 加上人民币符号
                min_value=0,  # 最小是0
                max_value=int(df["金额"].max()) if not df.empty else 100,  # 以最大金额为上限
            ),
            "日期": st.column_config.DateColumn(
                "日期",
                format="YYYY-MM-DD",  # 强制日期格式整齐
            ),
            "谁出的钱": st.column_config.TextColumn(
                "谁出的钱",
                validate="^.{1,10}$"  # 限制名字不能太长(1-10个字)
            ),
        }
    )