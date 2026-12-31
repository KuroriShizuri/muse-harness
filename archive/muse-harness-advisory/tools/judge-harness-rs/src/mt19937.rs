//! MT19937 + `random.Random` CPython (untuk `shuffle_sources` di
//! build_packet): init_genrand, init_by_array (kurung C yang benar:
//! `(mt[i] ^ (...)) + key[j] + j`, BUKAN xor dengan jumlahnya),
//! `getrandbits` (kata rendah penuh, kata terakhir hanya bit ATAS),
//! `_randbelow`, dan `shuffle` (Fisher-Yates mundur).
//!
//! Seeding: int seed Python -> kata u32 little-endian dari abs(seed);
//! seed 0 -> [0]. Diverifikasi terhadap vektor referensi resmi
//! (init_genrand(5489) dan init_by_array([0x123,0x234,0x345,0x456]))
//! serta 5 nilai probe `getrandbits(32)` Python.

const N: usize = 624;
const M: usize = 397;
const MATRIX_A: u32 = 0x9908b0df;
const UPPER_MASK: u32 = 0x80000000;
const LOWER_MASK: u32 = 0x7fffffff;

pub struct Mt19937 {
    state: [u32; N],
    idx: usize,
}

impl Mt19937 {
    /// `random.Random(seed)` dengan seed int: kata-kata u32 little-endian
    /// dari abs(seed); seed 0 -> [0].
    pub fn from_int_seed(seed: i64) -> Self {
        let mut words: Vec<u32> = Vec::new();
        let mut n = (seed as i128).unsigned_abs();
        if n == 0 {
            words.push(0);
        } else {
            while n > 0 {
                words.push((n & 0xffffffff) as u32);
                n >>= 32;
            }
        }
        Self::from_key(&words)
    }

    pub fn from_key(key: &[u32]) -> Self {
        let mut state = [0u32; N];
        state[0] = 19650218;
        for i in 1..N {
            state[i] = (1812433253u32
                .wrapping_mul(state[i - 1] ^ (state[i - 1] >> 30)))
                .wrapping_add(i as u32);
        }
        let mut i = 1usize;
        let mut j = 0usize;
        let k = N.max(key.len());
        for _ in 0..k {
            // Perhatian: + key[j] + j di LUAR xor (sesuai C).
            state[i] = (state[i]
                ^ ((state[i - 1] ^ (state[i - 1] >> 30)).wrapping_mul(1664525)))
                .wrapping_add(key[j])
                .wrapping_add(j as u32);
            i += 1;
            j += 1;
            if i >= N {
                state[0] = state[N - 1];
                i = 1;
            }
            if j >= key.len() {
                j = 0;
            }
        }
        for _ in 0..N - 1 {
            // Perhatian: - i di LUAR xor (sesuai C).
            state[i] = (state[i]
                ^ ((state[i - 1] ^ (state[i - 1] >> 30)).wrapping_mul(1566083941)))
                .wrapping_sub(i as u32);
            i += 1;
            if i >= N {
                state[0] = state[N - 1];
                i = 1;
            }
        }
        state[0] = 0x80000000;
        Mt19937 { state, idx: N }
    }

    fn twist(&mut self) {
        for kk in 0..N - M {
            let y = (self.state[kk] & UPPER_MASK) | (self.state[kk + 1] & LOWER_MASK);
            self.state[kk] = self.state[kk + M] ^ (y >> 1) ^ if y & 1 != 0 { MATRIX_A } else { 0 };
        }
        for kk in N - M..N - 1 {
            let y = (self.state[kk] & UPPER_MASK) | (self.state[kk + 1] & LOWER_MASK);
            self.state[kk] =
                self.state[kk - (N - M)] ^ (y >> 1) ^ if y & 1 != 0 { MATRIX_A } else { 0 };
        }
        let y = (self.state[N - 1] & UPPER_MASK) | (self.state[0] & LOWER_MASK);
        self.state[N - 1] = self.state[M - 1] ^ (y >> 1) ^ if y & 1 != 0 { MATRIX_A } else { 0 };
        self.idx = 0;
    }

    pub fn gen_u32(&mut self) -> u32 {
        if self.idx >= N {
            self.twist();
        }
        let mut y = self.state[self.idx];
        self.idx += 1;
        y ^= y >> 11;
        y ^= (y << 7) & 0x9d2c5680;
        y ^= (y << 15) & 0xefc60000;
        y ^= y >> 18;
        y
    }

    /// `getrandbits(k)`: k<=32 -> `gen_u32() >> (32-k)`; k>32 -> kata
    /// rendah penuh, kata terakhir hanya bit ATAS (top_bits).
    pub fn getrandbits(&mut self, k: u32) -> u128 {
        if k == 0 {
            return 0;
        }
        if k <= 32 {
            return (self.gen_u32() >> (32 - k)) as u128;
        }
        let n_words = ((k + 31) / 32) as usize;
        let mut res: u128 = 0;
        for i in 0..n_words - 1 {
            res |= (self.gen_u32() as u128) << (32 * i);
        }
        let top_bits = k - 32 * (n_words - 1) as u32;
        res |= ((self.gen_u32() >> (32 - top_bits)) as u128) << (32 * (n_words - 1));
        res
    }

    /// `_randbelow(n)`: k = bit_length(n); ulang selama r >= n.
    pub fn randbelow(&mut self, n: u64) -> u64 {
        debug_assert!(n >= 1);
        let k = 64 - n.leading_zeros();
        loop {
            let r = self.getrandbits(k) as u64;
            if r < n {
                return r;
            }
        }
    }

    /// `random.shuffle`: untuk i dari len-1 turun ke 1: j=_randbelow(i+1).
    pub fn shuffle<T>(&mut self, x: &mut [T]) {
        for i in (1..x.len()).rev() {
            let j = self.randbelow((i + 1) as u64) as usize;
            x.swap(i, j);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn reference_vectors() {
        // init_genrand(5489)
        let mut mt = Mt19937 { state: [0; N], idx: N };
        mt.state[0] = 5489;
        for i in 1..N {
            mt.state[i] = (1812433253u32
                .wrapping_mul(mt.state[i - 1] ^ (mt.state[i - 1] >> 30)))
                .wrapping_add(i as u32);
        }
        let got: Vec<u32> = (0..5).map(|_| mt.gen_u32()).collect();
        assert_eq!(got, [3499211612, 581869302, 3890346734, 3586334585, 545404204]);
        // init_by_array([0x123, 0x234, 0x345, 0x456])
        let mut mt = Mt19937::from_key(&[0x123, 0x234, 0x345, 0x456]);
        let got: Vec<u32> = (0..5).map(|_| mt.gen_u32()).collect();
        assert_eq!(got, [1067595299, 955945823, 477289528, 4107218783, 4228976476]);
        // Nilai probe Python getrandbits(32)
        for (seed, want) in [
            (0i64, [3626764237u32, 1654615998, 3255389356]),
            (1, [577090037, 2444712010, 3639700191]),
            (42, [2746317213, 478163327, 107420369]),
        ] {
            let mut mt = Mt19937::from_int_seed(seed);
            let got: Vec<u32> = (0..3).map(|_| mt.getrandbits(32) as u32).collect();
            assert_eq!(got, want, "seed {}", seed);
        }
        // Shuffle seed 42, n=4 -> [2,1,3,0]
        let mut mt = Mt19937::from_int_seed(42);
        let mut v = vec![0, 1, 2, 3];
        mt.shuffle(&mut v);
        assert_eq!(v, vec![2, 1, 3, 0]);
    }
}
