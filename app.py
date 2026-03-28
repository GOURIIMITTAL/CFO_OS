import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

DB_PATH = "/Users/gourimittal/Desktop/OSproject/cfo_os/data/db/cfo_os.db"

def load(sql):
    conn = sqlite3.connect(DB_PATH)
    df   = pd.read_sql_query(sql, conn)
    conn.close()
    return df

st.set_page_config(page_title="CFO-OS", page_icon="📊", layout="wide")
st.title("📊 AI-Native CFO Operating System")
st.caption("Zaggle x COMET26 — Spend Intelligence, FP&A, Treasury, Compliance")
st.divider()

txn_df     = load("SELECT * FROM transactions_enriched")
dept_var   = load("SELECT * FROM fpa_variance")
treasury   = load("SELECT * FROM treasury_monthly ORDER BY month")
compliance = load("SELECT * FROM compliance_close_status")

k1,k2,k3,k4,k5 = st.columns(5)
k1.metric("Total Spend",     f"INR {txn_df['amount'].sum()/1e6:.2f}M")
k2.metric("Critical Alerts", int((txn_df['risk_tier']=="CRITICAL").sum()), delta="action needed", delta_color="inverse")
k3.metric("Anomaly Rate",    f"{txn_df['ml_anomaly'].mean()*100:.1f}%")
k4.metric("Recon Rate",      f"{compliance['reconciliation_pct'].mean():.1f}%")
k5.metric("Cash Balance",    f"INR {treasury['running_balance'].iloc[-1]/1e6:.2f}M")
st.divider()

tab1,tab2,tab3,tab4,tab5 = st.tabs([
    "Spend Intelligence","FP&A","Treasury","Compliance","Agent Briefs"
])

with tab1:
    st.subheader("Spend Intelligence")
    c1,c2 = st.columns(2)
    with c1:
        tc = txn_df["risk_tier"].value_counts().reset_index()
        tc.columns = ["Risk Tier","Count"]
        cm = {"CRITICAL":"#e74c3c","HIGH":"#e67e22","MEDIUM":"#3498db","LOW":"#27ae60"}
        st.plotly_chart(px.bar(tc,x="Risk Tier",y="Count",color="Risk Tier",
            color_discrete_map=cm,title="Transactions by Risk Tier"), use_container_width=True)
    with c2:
        ds = txn_df.groupby("department")["amount"].sum().reset_index()
        st.plotly_chart(px.pie(ds,names="department",values="amount",
            title="Spend by Department"), use_container_width=True)
    st.subheader("Top Alerts")
    alerts = txn_df[txn_df["risk_tier"].isin(["CRITICAL","HIGH"])]        [["txn_id","date","employee_name","department","vendor",
          "category","amount","risk_tier","risk_score"]]        .sort_values("risk_score",ascending=False).head(20).reset_index(drop=True)
    alerts["amount"] = alerts["amount"].apply(lambda x: f"INR {x:,.0f}")
    st.dataframe(alerts, use_container_width=True)

with tab2:
    st.subheader("FP&A — Budget vs Actual")
    c1,c2 = st.columns(2)
    with c1:
        fig = go.Figure()
        fig.add_trace(go.Bar(name="Budget",x=dept_var["department"],y=dept_var["total_budget"],marker_color="steelblue"))
        fig.add_trace(go.Bar(name="Actual",x=dept_var["department"],y=dept_var["total_actual"],marker_color="tomato"))
        fig.update_layout(barmode="group",title="Budget vs Actual")
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        fig2 = px.bar(dept_var,x="department",y="variance_pct",color="status",
            color_discrete_map={"OVER BUDGET":"tomato","UNDER BUDGET":"steelblue","ON TRACK":"mediumseagreen"},
            title="Variance % by Department")
        fig2.add_hline(y=0,line_dash="dash",line_color="gray")
        st.plotly_chart(fig2, use_container_width=True)
    try:
        sc = load("SELECT * FROM fpa_scenarios")
        fig3 = go.Figure()
        for col,color in [("Optimistic","green"),("Base","steelblue"),("Pessimistic","tomato")]:
            fig3.add_trace(go.Bar(name=col,x=sc["Month"],y=sc[col],marker_color=color))
        fig3.update_layout(barmode="group",title="Scenario Simulation")
        st.plotly_chart(fig3, use_container_width=True)
    except Exception:
        pass

with tab3:
    st.subheader("Treasury — Cash Flow")
    c1,c2 = st.columns(2)
    with c1:
        fig = go.Figure()
        fig.add_trace(go.Bar(name="Inflow",x=treasury["month"],y=treasury["total_inflow"],marker_color="mediumseagreen"))
        fig.add_trace(go.Bar(name="Outflow",x=treasury["month"],y=treasury["total_outflow"],marker_color="tomato"))
        fig.update_layout(barmode="group",title="Monthly Inflow vs Outflow")
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        fig2 = px.line(treasury,x="month",y="running_balance",title="Cumulative Cash Balance",markers=True)
        fig2.add_hline(y=0,line_dash="dash",line_color="red")
        st.plotly_chart(fig2, use_container_width=True)
    try:
        fc30 = load("SELECT * FROM treasury_forecast_30d ORDER BY date")
        fig3 = px.line(fc30,x="date",y="cumulative_forecast",title="30-Day Cash Forecast")
        fig3.add_hline(y=0,line_dash="dash",line_color="red")
        st.plotly_chart(fig3, use_container_width=True)
    except Exception:
        pass

with tab4:
    st.subheader("Compliance & Close")
    c1,c2 = st.columns(2)
    with c1:
        fig = px.bar(compliance.sort_values("reconciliation_pct"),
            x="reconciliation_pct",y="account_name",color="close_status",orientation="h",
            color_discrete_map={"CLOSED":"mediumseagreen","IN PROGRESS":"steelblue","NEEDS ATTENTION":"tomato"},
            title="Reconciliation % by Account")
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        sc2 = compliance["close_status"].value_counts().reset_index()
        sc2.columns = ["Status","Count"]
        fig2 = px.pie(sc2,names="Status",values="Count",title="Close Status",
            color_discrete_map={"CLOSED":"mediumseagreen","IN PROGRESS":"steelblue","NEEDS ATTENTION":"tomato"})
        st.plotly_chart(fig2, use_container_width=True)
    st.dataframe(compliance, use_container_width=True)

with tab5:
    st.subheader("AI Agent Outputs (Gemini)")
    try:
        agent_df = load("SELECT * FROM agent_outputs")
        for _,row in agent_df.iterrows():
            with st.expander(f"Agent: {row['agent']}  |  {str(row['generated_at'])[:19]}"):
                st.text(row["output"])
    except Exception:
        st.info("Run Section 5 in the notebook first, then refresh.")
