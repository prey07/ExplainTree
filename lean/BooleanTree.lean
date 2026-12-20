/-!
# T3 (phần tồn tại): Mọi hàm Boole n biến đều biểu diễn được bằng cây quyết định

Không phụ thuộc Mathlib, không dùng `sorry`, không thêm `axiom`.
Chứng minh bằng quy nạp theo `n`:
- Cây `BTree n` biểu diễn một hàm từ `(Fin n → Bool)` về `Bool`.
- Với mọi `f : (Fin n → Bool) → Bool`, tồn tại cây `t : BTree n` sao cho
  `eval t x = f x` với mọi `x`, và `leaves t ≤ 2^n`.
-/

namespace ExplainTree

/-- Ghép thêm một bit `b` vào đầu vector `rest : Fin n → Bool`. -/
def bcons {n : Nat} (b : Bool) (rest : Fin n → Bool) : Fin (n + 1) → Bool
  | ⟨0, _⟩ => b
  | ⟨k + 1, h⟩ => rest ⟨k, Nat.lt_of_succ_lt_succ h⟩

/-- Cây quyết định nhị phân trên `n` biến Boole (mỗi mức hỏi một biến). -/
inductive BTree : Nat → Type where
  | leaf : Bool → BTree n
  | node : BTree n → BTree n → BTree (n + 1)

/-- Đánh giá cây trên một bộ giá trị `x : Fin n → Bool`. -/
def BTree.eval : {n : Nat} → BTree n → (Fin n → Bool) → Bool
  | _, .leaf b, _ => b
  | n + 1, .node tFalse tTrue, x =>
      if x ⟨0, Nat.zero_lt_succ n⟩ then
        tTrue.eval (fun i => x i.succ)
      else
        tFalse.eval (fun i => x i.succ)

/-- Đếm số lá của cây. -/
def BTree.leaves : {n : Nat} → BTree n → Nat
  | _, .leaf _ => 1
  | _, .node tFalse tTrue => tFalse.leaves + tTrue.leaves

/-- Xây dựng cây chuẩn cho hàm Boole `n` biến bằng tách theo biến đầu tiên. -/
def buildTree : (n : Nat) → ((Fin n → Bool) → Bool) → BTree n
  | 0, f => .leaf (f Fin.elim0)
  | n + 1, f =>
      let fFalse := fun (rest : Fin n → Bool) => f (bcons false rest)
      let fTrue  := fun (rest : Fin n → Bool) => f (bcons true rest)
      .node (buildTree n fFalse) (buildTree n fTrue)

/-- Tính đúng: `buildTree n f` biểu diễn chính xác `f` trên mọi đầu vào. -/
theorem buildTree_correct :
    ∀ (n : Nat) (f : (Fin n → Bool) → Bool) (x : Fin n → Bool),
      (buildTree n f).eval x = f x
  | 0, f, x => by
      have h : (Fin.elim0 : Fin 0 → Bool) = x := by
        funext i
        exact Fin.elim0 i
      rw [← h]
      rfl
  | n + 1, f, x => by
      simp only [buildTree, BTree.eval]
      cases h0 : x ⟨0, Nat.zero_lt_succ n⟩ with
      | false =>
          simp only [Bool.false_eq_true, ↓reduceIte]
          have ih := buildTree_correct n (fun rest => f (bcons false rest)) (fun i => x i.succ)
          have hcons : bcons false (fun i : Fin n => x i.succ) = x := by
            funext ⟨val, hlt⟩
            cases val with
            | zero => exact h0.symm
            | succ k => rfl
          simpa [hcons] using ih
      | true =>
          simp only [↓reduceIte]
          have ih := buildTree_correct n (fun rest => f (bcons true rest)) (fun i => x i.succ)
          have hcons : bcons true (fun i : Fin n => x i.succ) = x := by
            funext ⟨val, hlt⟩
            cases val with
            | zero => exact h0.symm
            | succ k => rfl
          simpa [hcons] using ih

/-- Cận trên số lá: `leaves (buildTree n f) ≤ 2^n`. -/
theorem buildTree_leaves_le :
    ∀ (n : Nat) (f : (Fin n → Bool) → Bool),
      (buildTree n f).leaves ≤ 2 ^ n
  | 0, _ => by simp [buildTree, BTree.leaves]
  | n + 1, f => by
      simp only [buildTree, BTree.leaves, Nat.pow_succ]
      have h1 := buildTree_leaves_le n (fun rest => f (bcons false rest))
      have h2 := buildTree_leaves_le n (fun rest => f (bcons true rest))
      omega

/-- Định lý T3 (phần tồn tại): mọi hàm Boole n biến đều có cây quyết định với ≤ 2^n lá. -/
theorem exists_decision_tree (n : Nat) (f : (Fin n → Bool) → Bool) :
    ∃ t : BTree n, (∀ x, t.eval x = f x) ∧ t.leaves ≤ 2 ^ n :=
  ⟨buildTree n f, buildTree_correct n f, buildTree_leaves_le n f⟩

end ExplainTree
