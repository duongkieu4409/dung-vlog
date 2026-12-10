// Kiểu dữ liệu dùng chung giữa web và thợ xử lý (tho.py). Tên trường giữ đúng như file JSON trong kho.
export type Tep = { ma: string; ten: string; kich: number; luc: string };
export type Tu = { tu: number; den: number; chu: string };
export type Khay = "chinh" | "vang" | "xam";
export type Canh = {
  id: number; tu: number; den: number; loai: "loi" | "khong_loi"; loi?: string; tu_ngu?: Tu[]; ngon_ngu?: string;
  de_xuat: "giu" | "cat" | "rut"; rut_con?: number; ly_do: string; ghi_chu: string[]; diem: number; khay: Khay;
  cat_trong?: { tu: number; den: number; ly_do: string }[]; loai_ai?: string | null; mo_ta?: string; loi_ai?: string; ai_bo?: string;
};
export type Video = { so: number; ten: string; dai: number; rong: number; cao: number; canh: Canh[]; o_anh?: { cot: number; rong: number; cao: number } };
export type KetQuaAi = { tieu_de?: string; caption?: string; hashtag?: string[]; bia?: { vi: number; id: number; ly_do?: string }; nhac?: string; viec?: Record<string, string> };
export type Bang = { video: Video[]; hong?: number[]; ai?: KetQuaAi };
export type DuyetCanh = { khay?: Khay; day_du?: boolean; bo_cat_trong?: boolean; lech?: number; loi_sua?: string };
export type Duyet = { canh?: Record<string, DuyetCanh>; thu_tu?: string[]; phu_de?: boolean; net_cao?: boolean; chong_rung?: boolean; nhac?: { ma: string; ten: string } | null };
export type Pha = "phan_tich" | "cho_duyet" | "dung" | "xong" | "loi";
export type TrangThai = { pha: Pha; luc: number; loi?: string; ra?: string[] };
export type Viec = { video: { ma: string; ten: string }[]; ai_nhin: boolean; tao_luc: number; nhac_co?: string[] };
export type Tien = Record<string, { buoc: string; luc: number; loi?: string; dai?: number }>;

export const LOAI_AI: Record<string, string> = {
  phong_canh: "Phong cảnh", vo_chong: "Hai vợ chồng", tre_con: "Trẻ con", bua_an: "Bữa ăn", sinh_hoat: "Sinh hoạt",
  trong_xe: "Trong xe", noi_truoc_may: "Nói trước máy", mat_dat: "Quay xuống đất", nham_chan: "Không có gì",
};

/** Số giây một cảnh góp vào vlog, tính giống dung.py (khoang_canh). */
export function daiGiu(k: Canh, d: DuyetCanh | undefined): number {
  if ((d?.khay ?? k.khay) !== "chinh") return 0;
  const dai = k.den - k.tu;
  if (d?.day_du || k.de_xuat === "cat") return dai - (d?.bo_cat_trong ? 0 : catTrong(k));
  if (k.de_xuat === "rut") return Math.min(k.rut_con ?? 3, dai);
  return dai - (d?.bo_cat_trong ? 0 : catTrong(k));
}
const catTrong = (k: Canh) => (k.cat_trong ?? []).reduce((s, c) => s + c.den - c.tu, 0);
export const giay = (s: number) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
