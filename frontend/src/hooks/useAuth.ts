"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { getMe } from "@/lib/api";
import { useAppStore } from "@/store/store";
import type { User } from "@/types";

export function useAuth(requireAuth = true) {
  const router = useRouter();
  const { user, setUser } = useAppStore();
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function check() {
      try {
        const me: User = await getMe();
        setUser(me);
      } catch {
        setUser(null);
        if (requireAuth) router.push("/login");
      } finally {
        setLoading(false);
      }
    }
    check();
  }, [requireAuth, router, setUser]);

  return { user, loading };
}
