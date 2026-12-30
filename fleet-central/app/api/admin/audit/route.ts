import { NextRequest, NextResponse } from "next/server";
import { assertOperatorOrAdmin } from "@/lib/admin-auth";
import { supabaseAdmin } from "@/lib/supabase-admin";

export async function GET(req: NextRequest) {
  const auth = assertOperatorOrAdmin(req);
  if (!auth.ok) return NextResponse.json(auth, { status: 401 });

  const limit = Math.min(Number(req.nextUrl.searchParams.get("limit") || "40"), 200);
  const station = req.nextUrl.searchParams.get("station")?.toUpperCase() || "";

  const sb = supabaseAdmin();
  let q = sb
    .from("fleet_admin_audit")
    .select("id, at, actor, action, station_code, detail")
    .order("at", { ascending: false })
    .limit(limit);

  if (station) q = q.ilike("station_code", `%${station}%`);

  const { data, error } = await q;
  if (error) return NextResponse.json({ ok: false, error: error.message }, { status: 500 });

  return NextResponse.json({ ok: true, audit: data || [] });
}