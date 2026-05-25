#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import streamlit as st
import pandas as pd
import re
from collections import defaultdict

st.set_page_config(page_title="售罄组装拆分计算工具", layout="wide")

def parse_product_name(name):
    """解析商品名称，提取基础名称和倍数"""
    match = re.search(r'(.*?)\*(\d+)$', name.strip())
    if match:
        base_name = match.group(1).strip()
        multiplier = int(match.group(2))
        return base_name, multiplier
    else:
        return name.strip(), 1

def match_products(df_goods, df_assembly, df_store):
    """匹配三个Excel文件"""
    goods_barcodes = set()
    goods_data = []
    for _, row in df_goods.iterrows():
        barcode = str(row['条码']).strip() if pd.notna(row['条码']) else ''
        if barcode:
            goods_barcodes.add(barcode)
            goods_data.append({
                '条码': barcode,
                '名称': row['名称（必填）'],
                '分类': row['分类（必填）'],
                '库存量': row['库存量']
            })

    df_goods_barcode = pd.DataFrame(goods_data)

    assembly_barcodes = set()
    for _, row in df_assembly.iterrows():
        big_barcode = str(row['大件商品条码']).strip() if pd.notna(row['大件商品条码']) else ''
        small_barcode = str(row['小件商品条码']).strip() if pd.notna(row['小件商品条码']) else ''
        if big_barcode:
            assembly_barcodes.add(big_barcode)
        if small_barcode:
            assembly_barcodes.add(small_barcode)

    matched_barcodes = goods_barcodes & assembly_barcodes
    df_matched = df_goods_barcode[df_goods_barcode['条码'].isin(matched_barcodes)]

    store_barcodes = set()
    for _, row in df_store.iterrows():
        barcode = str(row['商品条码']).strip() if pd.notna(row['商品条码']) else ''
        if barcode:
            store_barcodes.add(barcode)

    df_in_store = df_matched[df_matched['条码'].isin(store_barcodes)]
    return df_in_store

def process_inventory(df):
    """处理库存逻辑（精确补足到至少1个库存，逐级组装，拆分允许清零）"""
    products = defaultdict(list)

    for _, row in df.iterrows():
        name = str(row['名称'])
        barcode = str(row['条码'])
        category = str(row['分类'])
        stock = int(row['库存量']) if pd.notna(row['库存量']) else 0

        base_name, multiplier = parse_product_name(name)
        products[base_name].append({
            '名称': name,
            '条码': barcode,
            '分类': category,
            '库存量': stock,
            '倍数': multiplier,
            '最小单位库存': stock * multiplier
        })

    results = []

    for base_name, items in products.items():
        items_sorted = sorted(items, key=lambda x: x['倍数'])
        multipliers = [it['倍数'] for it in items_sorted]

        barcode_by_mult = {it['倍数']: it['条码'] for it in items_sorted}
        stock = {it['倍数']: it['库存量'] for it in items_sorted}
        actions = {bc: {'status': '', 'barcode': ''} for bc in barcode_by_mult.values()}
        original_total_min = sum(it['库存量'] * it['倍数'] for it in items_sorted)

        def ensure_stock(mult, needed):
            current = stock[mult]
            if current >= needed:
                return True

            if mult == 1:
                return False

            shortage = needed - current

            for big_mult in sorted(multipliers):
                if big_mult <= mult:
                    continue
                if stock[big_mult] > 0 and big_mult % mult == 0:
                    pieces = big_mult // mult
                    stock[big_mult] -= 1
                    stock[mult] += pieces
                    bc = barcode_by_mult[mult]
                    if actions[bc]['status'] == '':
                        actions[bc]['status'] = f"可拆分{big_mult}规格组装"
                        actions[bc]['barcode'] = barcode_by_mult[big_mult]
                    return ensure_stock(mult, needed)

            lower_mult = None
            for m in reversed(multipliers):
                if m < mult and mult % m == 0:
                    lower_mult = m
                    break
            if lower_mult is None:
                return False

            need_per_one = mult // lower_mult
            produce = shortage
            lower_needed = produce * need_per_one
            if not ensure_stock(lower_mult, lower_needed + 1):
                return False

            stock[lower_mult] -= lower_needed
            stock[mult] += produce
            bc = barcode_by_mult[mult]
            if actions[bc]['status'] == '':
                actions[bc]['status'] = f"需组装{produce}个(使用{lower_mult}x{need_per_one})"
                actions[bc]['barcode'] = barcode_by_mult[lower_mult]
            return True

        for mult in reversed(multipliers):
            if stock[mult] == 0:
                if mult > 1:
                    ensure_stock(mult, 1)
                else:
                    bc = barcode_by_mult[1]
                    actions[bc]['status'] = '异常-最小规格库存为0'

        for item in items:
            bc = item['条码']
            status = actions[bc]['status']
            if item['库存量'] > 0 and status == '':
                status = ''
            results.append({
                '基础名称': base_name,
                '名称': item['名称'],
                '条码': bc,
                '分类': item['分类'],
                '倍数': item['倍数'],
                '库存量': item['库存量'],
                '最小单位库存': item['库存量'] * item['倍数'],
                '总最小单位库存': original_total_min,
                '状态': status,
                '组装/拆分条码': actions[bc]['barcode']
            })

    return pd.DataFrame(results)

def main():
    st.title("📦 售罄组装拆分计算工具")
    st.markdown("---")

    st.sidebar.header("📁 上传文件")
    goods_file = st.sidebar.file_uploader("商品资料.xlsx", type="xlsx")
    assembly_file = st.sidebar.file_uploader("组装拆分.xlsx", type="xlsx")
    store_file = st.sidebar.file_uploader("门店商品导出.xlsx", type="xlsx")

    if goods_file and assembly_file and store_file:
        with st.spinner("正在读取并处理数据..."):
            try:
                df_goods = pd.read_excel(goods_file)
                df_assembly = pd.read_excel(assembly_file)
                df_store = pd.read_excel(store_file)

                df_matched = match_products(df_goods, df_assembly, df_store)
                
                if df_matched.empty:
                    st.warning("⚠️ 没有匹配到任何商品，请检查数据。")
                    return

                df_result = process_inventory(df_matched)

                st.subheader("📊 计算结果")
                st.dataframe(df_result)

                abnormal_count = len(df_result[df_result['状态'].str.contains('异常', na=False)])
                need_assemble_count = len(df_result[df_result['状态'].str.contains('需组装|可拆分|需调整', na=False)])

                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("总商品数", len(df_result))
                with col2:
                    st.metric("异常商品", abnormal_count)
                with col3:
                    st.metric("需组装/调整", need_assemble_count)

                @st.cache_data
                def convert_df(df):
                    return df.to_csv(index=False, encoding='utf-8-sig')

                csv = convert_df(df_result)
                st.download_button(
                    label="📥 下载结果",
                    data=csv,
                    file_name="售罄组装拆分结果.csv",
                    mime="text/csv"
                )

            except Exception as e:
                st.error(f"❌ 处理失败：{str(e)}")

    else:
        st.info("请在左侧上传三个Excel文件：\n- 商品资料.xlsx\n- 组装拆分.xlsx\n- 门店商品导出.xlsx")

if __name__ == '__main__':
    main()
