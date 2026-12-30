import { NextRequest, NextResponse } from "next/server";
import { assertAdmin } from "@/lib/admin-auth";
import { supabaseAdmin } from "@/lib/supabase-admin";

export async function GET(req: NextRequest) {
  const admin = assertAdmin(req);
  if (!admin.ok) return NextResponse.json(admin, { status: 401 });

  const sb = supabaseAdmin();
  const { data, error } = await sb
    .from("fleet_admin_audit")
    .select("id, at, actor, action, station_code, detail")
    .order("at", { ascending: false })
    .limit(100);

  if (error) return NextResponse.json({ ok: false, error: error.message }, { status: 500 });
  return NextResponse.json({ ok: true, audit: data });
}